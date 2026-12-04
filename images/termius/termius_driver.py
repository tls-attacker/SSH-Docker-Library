#!/usr/bin/env python3
"""Drives the Termius desktop app through one SSH connection, like the other automated client images.

    termius-client HOST PORT USERNAME PASSWORD [COMMAND]

Termius runs under Xvfb and is driven through the Chrome DevTools Protocol of its renderer, never through screen
coordinates. The connection is opened with an ssh:// deep link, which Termius accepts without an account. The driver
only answers the steps of the connection wizard that the SSH connection depends on:

- username step: confirmed (the username comes from the deep link)
- unknown host key: answered as ACCEPT_HOSTKEY says (see README.md): Add and continue, Continue or Close
- changed host key: Replace, or Cancel for ACCEPT_HOSTKEY=no (Termius has no "accept once" for it)
- password prompt: answered with PASSWORD, at most TERMIUS_PASSWORD_PROMPTS times

Whether the connection is up or over is read from Termius' TCP socket to HOST:PORT, not from the screen: the driver
exits once that connection is closed, 0 if there was one, 1 otherwise. COMMAND is accepted for compatibility with
the other images and ignored (the terminal only renders to a canvas). TERMIUS_TIMEOUT (seconds, default 120) bounds
the whole run. After the connection closed, the app stays up for TERMIUS_LINGER seconds (default 30) before
the driver stops it. TERMIUS_DEBUG=1 logs every screen. TERMINAL_LOG names a file that receives everything Termius
writes to its terminal emulator (see TerminalLog).

Host keys in /root/.ssh/known_hosts are imported into Termius with its own "Import" action of the Known Hosts screen
before connecting, so a known or conflicting server can be set up as for the other images. Termius' import keeps only
the first key of each host and takes comment lines for hosts. In turn, known_hosts mirrors Termius' (encrypted) trust
store while the driver runs, so accepting or replacing a key changes known_hosts as with OpenSSH.
"""
import base64
import ipaddress
import json
import os
import signal
import socket
import subprocess
import sys
import time
import urllib.request
from urllib.parse import quote

import websocket

APP = "/opt/Termius/termius-app"
PROFILE = os.path.expanduser("~/.config/Termius")
KNOWN_HOSTS = os.path.expanduser("~/.ssh/known_hosts")
APP_FLAGS = ["--no-sandbox", "--disable-dev-shm-usage", "--remote-debugging-port=0", "--remote-allow-origins=*",
             # Termius talks to its backend, Sentry and Google at random times. Offline, so that a traced run (e.g.
             # SSH-State-Learner's --observe) only sees the SSH connection: names resolve from /etc/hosts only (also
             # nsswitch.conf in the image), no QUIC, no DNS over HTTPS, no background networking
             "--host-resolver-rules=MAP * ~NOTFOUND , EXCLUDE localhost", "--disable-quic",
             "--disable-features=DnsOverHttps,DnsOverHttpsUpgrade,AsyncDns,NetworkTimeServiceQuerying",
             "--disable-background-networking", "--disable-component-update", "--disable-domain-reliability",
             "--no-pings"]

DEBUG = os.environ.get("TERMIUS_DEBUG") == "1"
TIMEOUT = float(os.environ.get("TERMIUS_TIMEOUT", "120"))
# Seconds the app stays up after the connection closed: stopping it makes processes start (Chromium helpers) that a
# tracer would see in whatever step it is reading; SSH-State-Learner's worker removes the container long before
LINGER = float(os.environ.get("TERMIUS_LINGER", "30"))
PASSWORD_PROMPTS = int(os.environ.get("TERMIUS_PASSWORD_PROMPTS", "3"))
# If set, what Termius writes to its terminal emulator is appended to this file (see TerminalLog)
TERMINAL_LOG_PATH = os.environ.get("TERMINAL_LOG")
POLL = 0.05

# ACCEPT_HOSTKEY values
HOSTKEY_ANSWERS = {"yes": "yes", "once": "once", "no": "no"}
HOSTKEY_BUTTONS = {"yes": ["Add and continue", "Accept and continue", "Update and continue", "Replace and continue"],
                   "once": ["Continue"],
                   "no": ["Close", "Cancel", "Disconnect"]}

# What the window shows: visible buttons, inputs and text. Also hides the sign-in modal, which covers the app until
# somebody logs in (the connection works underneath it).
SCREEN_JS = r"""
(() => {
  for (const m of document.querySelectorAll('.MuiModal-root')) {
    if (/Welcome to Termius|Get Started|Modern SSH client/.test(m.innerText || '')) m.style.display = 'none';
  }
  const visible = e => { const r = e.getBoundingClientRect(); return r.width > 0 && r.height > 0; };
  const buttons = [...document.querySelectorAll('button')].filter(visible).map(b => b.innerText.trim()).filter(Boolean);
  const inputs = [...document.querySelectorAll('input')].filter(visible).map(i => i.type + ':' + (i.name || ''));
  return JSON.stringify({buttons, inputs, text: document.body.innerText});
})()
"""


def log(*args):
    print("[termius-client]", *args, file=sys.stderr, flush=True)


class Cdp:
    """A minimal Chrome DevTools Protocol client for one page."""

    def __init__(self, url):
        self.ws = websocket.create_connection(url, suppress_origin=True, timeout=30)
        self.next_id = 0

    def call(self, method, **params):
        self.next_id += 1
        self.ws.send(json.dumps({"id": self.next_id, "method": method, "params": params}))
        while True:
            message = json.loads(self.ws.recv())
            if message.get("id") == self.next_id:
                if "error" in message:
                    raise RuntimeError(f"{method}: {message['error']}")
                return message.get("result", {})

    def eval(self, expression):
        result = self.call("Runtime.evaluate", expression=expression, returnByValue=True, awaitPromise=True)
        if "exceptionDetails" in result:
            raise RuntimeError(f"JavaScript failed: {json.dumps(result['exceptionDetails'])[:500]}")
        return result.get("result", {}).get("value")

    def click(self, label):
        """Clicks the visible button labelled exactly [label]."""
        return self.eval(
            "(() => { const b = [...document.querySelectorAll('button')].find(b => b.innerText.trim() === %s"
            " && b.getBoundingClientRect().width > 0); if (!b) return false; b.click(); return true; })()"
            % json.dumps(label))

    def type_into(self, selector, text):
        """Focuses the first visible element matching [selector], types [text] into it and presses Enter."""
        focused = self.eval(
            "(() => { const e = [...document.querySelectorAll(%s)].find(e => e.getBoundingClientRect().width > 0);"
            " if (!e) return false; e.focus(); return true; })()" % json.dumps(selector))
        if not focused:
            return False
        self.call("Input.insertText", text=text)
        self.call("Input.dispatchKeyEvent", type="rawKeyDown", key="Enter", code="Enter",
                  windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        self.call("Input.dispatchKeyEvent", type="char", key="Enter", code="Enter", text="\r",
                  unmodifiedText="\r", windowsVirtualKeyCode=13)
        self.call("Input.dispatchKeyEvent", type="keyUp", key="Enter", code="Enter",
                  windowsVirtualKeyCode=13, nativeVirtualKeyCode=13)
        return True

    def screen(self):
        return json.loads(self.eval(SCREEN_JS))


class Termius:
    def __init__(self, env):
        self.env = env
        self.process = None

    def start(self):
        devtools_file = os.path.join(PROFILE, "DevToolsActivePort")
        if os.path.exists(devtools_file):
            os.remove(devtools_file)
        self.process = subprocess.Popen([APP, *APP_FLAGS], env=self.env, stdout=subprocess.DEVNULL,
                                        stderr=None if DEBUG else subprocess.DEVNULL, start_new_session=True)
        port = wait_for(lambda: read_port(devtools_file), 30, "Termius did not open its DevTools port")
        target = wait_for(lambda: primary_page(port), 30, "Termius did not open its main window")
        cdp = Cdp(target["webSocketDebuggerUrl"])
        wait_for(lambda: cdp.eval("!!document.querySelector('button') && document.readyState === 'complete'"), 30,
                 "the main window did not finish loading")
        return cdp

    def open(self, url):
        """Hands [url] to the running instance, the way the desktop's URL handler would."""
        subprocess.run([APP, *APP_FLAGS[:2], url], env=self.env, stdout=subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL, timeout=30)

    def stop(self):
        if self.process and self.process.poll() is None:
            os.killpg(self.process.pid, signal.SIGTERM)
            try:
                self.process.wait(5)
            except subprocess.TimeoutExpired:
                os.killpg(self.process.pid, signal.SIGKILL)


def read_port(path):
    try:
        with open(path) as f:
            return int(f.readline().strip())
    except (OSError, ValueError):
        return None


def primary_page(port):
    try:
        targets = json.load(urllib.request.urlopen(f"http://127.0.0.1:{port}/json/list", timeout=2))
    except OSError:
        return None
    return next((t for t in targets if t.get("type") == "page" and "type=primary" in t.get("url", "")), None)


def wait_for(probe, seconds, failure):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        value = probe()
        if value:
            return value
        time.sleep(POLL)
    raise TimeoutError(failure)


def resolve(host, port):
    """The addresses HOST:PORT can be reached at, as Termius would connect to them. The container resolves names from
    /etc/hosts only, so HOST is an address, localhost or a name added with docker run --add-host."""
    return {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, port, proto=socket.IPPROTO_TCP)}


def own_socket_inodes():
    """The socket inodes of all processes in this container (its own PID namespace, also with --network host)."""
    inodes = set()
    for pid in filter(str.isdigit, os.listdir("/proc")):
        try:
            for fd in os.listdir(f"/proc/{pid}/fd"):
                target = os.readlink(f"/proc/{pid}/fd/{fd}")
                if target.startswith("socket:["):
                    inodes.add(target[8:-1])
        except OSError:
            continue
    return inodes


def proc_address(hex_address):
    address, port = hex_address.split(":")
    raw = bytes.fromhex(address)
    # /proc/net/tcp* print each 32-bit word in host (little endian) order
    raw = b"".join(raw[i:i + 4][::-1] for i in range(0, len(raw), 4))
    ip = ipaddress.ip_address(raw)
    if ip.version == 6 and ip.ipv4_mapped:
        ip = ip.ipv4_mapped
    return ip, int(port, 16)


def connections(addresses, port):
    """How many established TCP connections of this container's processes go to one of [addresses] at [port]."""
    inodes = own_socket_inodes()
    count = 0
    for table in ("/proc/net/tcp", "/proc/net/tcp6"):
        try:
            with open(table) as f:
                lines = f.readlines()[1:]
        except OSError:
            continue
        for line in lines:
            fields = line.split()
            # state 01 = ESTABLISHED
            if fields[3] != "01" or fields[9] not in inodes:
                continue
            if proc_address(fields[2]) in {(a, port) for a in addresses}:
                count += 1
    return count


def import_known_hosts(cdp):
    """Imports /root/.ssh/known_hosts with the Import button of the Known Hosts screen."""
    with open(KNOWN_HOSTS) as f:
        entries = [line for line in f if line.strip() and not line.lstrip().startswith("#")]
    if not entries:
        return
    count = """new Promise(resolve => {
        const q = indexedDB.open('known_hosts');
        q.onerror = () => resolve(-1);
        q.onsuccess = () => {
            const db = q.result;
            if (!db.objectStoreNames.contains('known_hosts')) { db.close(); resolve(0); return; }
            const c = db.transaction('known_hosts').objectStore('known_hosts').count();
            c.onsuccess = () => { db.close(); resolve(c.result); };
            c.onerror = () => { db.close(); resolve(-1); };
        };
    })"""
    before = cdp.eval(count)
    cdp.screen()  # hides the sign-in modal
    wait_for(lambda: cdp.click("Known Hosts"), 15, "no Known Hosts screen")
    wait_for(lambda: cdp.click("Import"), 15, "no Import button on the Known Hosts screen")
    # Termius may merge entries for the same host, so the import is over once the count stops changing
    wait_for(lambda: cdp.eval(count) > before, 15, "Termius did not import the known hosts")
    stored, stable_since = cdp.eval(count), time.monotonic()
    while time.monotonic() - stable_since < 0.5:
        time.sleep(POLL)
        now = cdp.eval(count)
        if now != stored:
            stored, stable_since = now, time.monotonic()
    log(f"imported {len(entries)} known_hosts lines as {stored - before} known hosts")


# Termius' trust store, decrypted, from its Redux state (entities.knownHosts), as "hostnames key" lines in Termius' order.
# The store is found once through React's fiber tree and kept in window.__termiusStore.
KNOWN_HOSTS_JS = r"""
(() => {
  if (!window.__termiusStore) {
    const root = document.getElementById('root') || document.body.firstElementChild;
    const key = root && Object.keys(root).find(k => k.startsWith('__reactContainer'));
    const stack = key ? [root[key]] : [];
    const seen = new Set();
    while (stack.length && !window.__termiusStore) {
      const fiber = stack.pop();
      if (!fiber || seen.has(fiber)) continue;
      seen.add(fiber);
      const props = fiber.memoizedProps;
      const store = props && (props.store || (props.value && props.value.store));
      if (store && typeof store.getState === 'function' && store.getState().entities) window.__termiusStore = store;
      if (fiber.child) stack.push(fiber.child);
      if (fiber.sibling) stack.push(fiber.sibling);
    }
  }
  if (!window.__termiusStore) return null;
  const hosts = window.__termiusStore.getState().entities.knownHosts || [];
  return [...hosts].sort((a, b) => a.local_id - b.local_id)
    .map(h => [h.marker, h.hostnames, String(h.key || '').trim()].filter(Boolean).join(' ') + '\n').join('');
})()
"""


class KnownHostsMirror:
    """Mirrors Termius' trust store into /root/.ssh/known_hosts, so that a watcher of that file (SSH-State-Learner's
    FILES channel) sees Termius trust or replace a key like it sees OpenSSH do so. Termius keeps its known hosts
    encrypted in IndexedDB and never writes known_hosts itself. In the format the learner seeds (one key per host
    pattern, no comments) the mirror of the imported store is byte for byte the seeded file, so only changes Termius
    makes later rewrite it."""

    def __init__(self, cdp):
        self.cdp = cdp
        self.broken = False

    def sync(self):
        if self.broken:
            return
        content = self.cdp.eval(KNOWN_HOSTS_JS)
        if content is None:
            self.broken = True
            log("Termius' known hosts store not found, known_hosts is not mirrored")
            return
        try:
            with open(KNOWN_HOSTS) as f:
                current = f.read()
        except FileNotFoundError:
            current = ""
        if content == current:
            return
        os.makedirs(os.path.dirname(KNOWN_HOSTS), exist_ok=True)
        temporary = KNOWN_HOSTS + ".tmp"
        with open(temporary, "w") as f:
            f.write(content)
        os.replace(temporary, KNOWN_HOSTS)
        log(f"known_hosts mirrors Termius' store: {content.count(chr(10))} entries")


# Records what Termius writes to its terminal emulator (xterm.js, rendered to a canvas): wraps Terminal.prototype.write
# once an instance exists, so every terminal's input is kept as it is handed over, escape sequences included. The
# instance is found through React's fiber tree. Returns whether the hook is in place.
TERMINAL_HOOK_JS = r"""
(() => {
  if (window.__sslcTerminalHooked) return true;
  if (!document.querySelector('.xterm')) return false;
  const isTerminal = o => o && typeof o === 'object' && o._core && o.buffer && o.buffer.active && typeof o.write === 'function';
  let terminal = null;
  const visit = (v, depth, seen) => {
    if (terminal || !v || typeof v !== 'object' || depth > 3 || seen.has(v)) return;
    seen.add(v);
    if (isTerminal(v)) { terminal = v; return; }
    if (v instanceof Node || v === window) return;
    let keys; try { keys = Object.keys(v); } catch (e) { return; }
    for (const k of keys.slice(0, 60)) { let c; try { c = v[k]; } catch (e) { continue; } visit(c, depth + 1, seen); }
  };
  const root = document.getElementById('root') || document.body.firstElementChild;
  const key = root && Object.keys(root).find(k => k.startsWith('__reactContainer'));
  const stack = key ? [root[key]] : [];
  const fibers = new Set();
  while (stack.length && !terminal) {
    const f = stack.pop();
    if (!f || fibers.has(f)) continue;
    fibers.add(f);
    const seen = new Set();
    visit(f.memoizedProps, 0, seen); visit(f.stateNode, 0, seen); visit(f.memoizedState, 0, seen); visit(f.ref, 0, seen);
    if (f.child) stack.push(f.child);
    if (f.sibling) stack.push(f.sibling);
  }
  if (!terminal) return false;
  window.__sslcTerminalWrites = [];
  const proto = Object.getPrototypeOf(terminal);
  const write = proto.write;
  const encoder = new TextEncoder();
  proto.write = function (data, callback) {
    try {
      const bytes = typeof data === 'string' ? encoder.encode(data) : new Uint8Array(data);
      let binary = '';
      for (let i = 0; i < bytes.length; i++) binary += String.fromCharCode(bytes[i]);
      window.__sslcTerminalWrites.push(btoa(binary));
    } catch (e) {}
    return write.call(this, data, callback);
  };
  window.__sslcTerminalHooked = true;
  return true;
})()
"""

# The writes recorded since the previous call, base64-encoded.
TERMINAL_DRAIN_JS = "(() => { const w = window.__sslcTerminalWrites || []; window.__sslcTerminalWrites = []; return w; })()"


class TerminalLog:
    """Appends what Termius writes to its terminal emulator to TERMINAL_LOG, for SSH-State-Learner's TERMINAL channel:
    the counterpart of a CLI client's writes to its tty. Termius renders the terminal to a canvas, so the bytes are
    taken where they enter xterm.js (see TERMINAL_HOOK_JS). Server text that Termius shows outside the terminal is not
    covered; in the free app, banners, debug and disconnect messages are not shown at all (checked with Termius
    10.4.1), and extended data is not written to the terminal either."""

    def __init__(self, cdp, path):
        self.cdp = cdp
        self.path = path
        self.hooked = False

    def poll(self):
        if not self.hooked:
            self.hooked = bool(self.cdp.eval(TERMINAL_HOOK_JS))
            if self.hooked:
                log("terminal writes are recorded")
            return
        writes = self.cdp.eval(TERMINAL_DRAIN_JS) or []
        if writes:
            with open(self.path, "ab") as f:
                for chunk in writes:
                    f.write(base64.b64decode(chunk))


def classify(screen):
    """Names the wizard step the connection tab shows, if any the connection waits for."""
    text, buttons = screen["text"], screen["buttons"]
    if "Are you sure you want to connect?" in text and "Add and continue" in buttons:
        return "hostkey"
    if "Replace" in buttons and "Add as new" in buttons:
        return "changed-hostkey"
    if any(i.startswith("password:") for i in screen["inputs"]):
        return "password"
    if "Continue & Save" in buttons:
        return "username"
    return None


def main(argv):
    if len(argv) < 5:
        print(__doc__, file=sys.stderr)
        return 2
    host, port, username, password = argv[1], int(argv[2]), argv[3], argv[4]
    answer_raw = os.environ.get("ACCEPT_HOSTKEY") or "yes"
    answer = HOSTKEY_ANSWERS.get(answer_raw.lower())
    if answer is None:
        log(f"unsupported ACCEPT_HOSTKEY value {answer_raw!r} (supported: yes, once, no)")
        return 2

    addresses = resolve(host, port)
    env = dict(os.environ, SHELL=os.environ.get("SHELL") or "/bin/bash",
               TERMIUS_ALLOWED_ADDRESSES=",".join(str(a) for a in addresses))
    termius = Termius(env)
    started = time.monotonic()
    connected = False
    try:
        cdp = termius.start()
        log(f"Termius up after {time.monotonic() - started:.1f}s")
        if os.path.exists(KNOWN_HOSTS):
            import_known_hosts(cdp)
        mirror = KnownHostsMirror(cdp)
        mirror.sync()
        terminal = TerminalLog(cdp, TERMINAL_LOG_PATH) if TERMINAL_LOG_PATH else None
        address = f"[{host}]" if ":" in host else host
        termius.open(f"ssh://{quote(username, safe='')}@{address}:{port}")

        passwords = 0
        last = None
        while time.monotonic() < started + TIMEOUT:
            if termius.process.poll() is not None:
                log("Termius exited")
                break
            mirror.sync()
            if terminal:
                terminal.poll()
            open_connections = connections(addresses, port)
            if open_connections and not connected:
                connected = True
                log(f"connected after {time.monotonic() - started:.1f}s")
            elif connected and not open_connections:
                log(f"connection closed after {time.monotonic() - started:.1f}s, stopping in {LINGER:.0f}s")
                linger_end = time.monotonic() + LINGER
                while time.monotonic() < linger_end and termius.process.poll() is None:
                    mirror.sync()
                    if terminal:
                        terminal.poll()
                    time.sleep(POLL)
                break

            screen = cdp.screen()
            step = classify(screen)
            if DEBUG and (step, screen["buttons"]) != last:
                log(f"step {step}: buttons={screen['buttons']} inputs={screen['inputs']}")
            last = (step, screen["buttons"])

            if step == "username":
                cdp.click("Continue & Save")
            elif step == "hostkey":
                clicked = next((label for label in HOSTKEY_BUTTONS[answer] if cdp.click(label)), None)
                log(f"host key prompt answered {answer} ({clicked})")
            elif step == "changed-hostkey":
                # Termius offers no "accept once" for a changed key: once replaces the stored key like yes
                clicked = "Cancel" if answer == "no" else "Replace"
                cdp.click(clicked)
                log(f"changed host key prompt answered {answer} ({clicked})")
            elif step == "password":
                if passwords >= PASSWORD_PROMPTS:
                    log("password prompt limit reached")
                    cdp.click("Close")
                else:
                    passwords += 1
                    cdp.type_into("input[type=password]", password)
                    log(f"password prompt {passwords} answered")
                    time.sleep(0.3)
            time.sleep(POLL)
        else:
            log(f"timed out after {TIMEOUT:.0f}s")
    except Exception as e:  # report and stop the app, the container ends either way
        log(f"failed: {e}")
    finally:
        termius.stop()
    return 0 if connected else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv))
