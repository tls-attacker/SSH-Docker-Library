#!/usr/bin/env python
"""Connects, authenticates with a password, runs one command in an exec channel, prints its output and disconnects.

Usage: automated_client.py host port user password [command]

Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it, keys
are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for this
connection only (once) or rejected (no). A key that differs from a known one for the host is always rejected
(HostKeyChanged). Conch looks hosts up without their port, which is why the learner's known_hosts lists the
plain host, too.
"""
import os
import shutil
import sys
import tempfile

from twisted.conch.client.knownhosts import KnownHostsFile
from twisted.conch.endpoints import SSHCommandClientEndpoint
from twisted.internet import defer, protocol, task
from twisted.python.filepath import FilePath

KNOWN_HOSTS = os.path.expanduser("~/.ssh/known_hosts")


class AnswerUI:
    """Answers Conch's host key prompt as configured instead of asking on the terminal."""

    def __init__(self, answer):
        self.answer = answer

    def prompt(self, text):
        print(text.decode(errors="replace") if isinstance(text, bytes) else text, file=sys.stderr)
        return defer.succeed(self.answer)

    def warn(self, text):
        print(text.decode(errors="replace") if isinstance(text, bytes) else text, file=sys.stderr)


def host_key_handling(prompt):
    """The known_hosts file and the answer to Conch's prompt for unknown keys."""
    if prompt is None:
        # an empty store of its own: every key is unknown and accepted
        return tempfile.mktemp(), True
    if prompt not in ("yes", "once", "no"):
        sys.exit("ACCEPT_HOSTKEY=%s is not supported by Twisted Conch" % prompt)
    if prompt == "once":
        # Conch stores every key it is told to accept, so a copy takes the key that is trusted only this once
        copy = tempfile.mktemp()
        if os.path.exists(KNOWN_HOSTS):
            shutil.copy(KNOWN_HOSTS, copy)
        return copy, True
    os.makedirs(os.path.dirname(KNOWN_HOSTS), exist_ok=True)
    return KNOWN_HOSTS, prompt == "yes"


class PrintOutput(protocol.Protocol):
    def connectionMade(self):
        self.finished = defer.Deferred()

    def dataReceived(self, data):
        sys.stdout.write(data.decode(errors="replace"))

    def connectionLost(self, reason):
        self.finished.callback(None)


async def run(reactor, host, port, user, password, command):
    path, answer = host_key_handling(os.environ.get("ACCEPT_HOSTKEY"))
    endpoint = SSHCommandClientEndpoint.newConnection(
        reactor,
        command.encode(),
        user.encode(),
        host,
        port,
        password=password.encode(),
        knownHosts=KnownHostsFile.fromPath(FilePath(path)),
        ui=AnswerUI(answer),
    )
    print("Trying to connect to: [host=%s, port=%d, username=%s]" % (host, port, user))
    output = await endpoint.connect(protocol.Factory.forProtocol(PrintOutput))
    # until the server closes the channel; the endpoint then closes the connection it opened
    await output.finished
    sys.stdout.flush()


def main():
    if len(sys.argv) < 5:
        sys.exit("Usage: automated_client.py host port user password [command]")
    host, port, user, password = sys.argv[1], int(sys.argv[2]), sys.argv[3], sys.argv[4]
    command = sys.argv[5] if len(sys.argv) > 5 else "pwd"
    task.react(lambda reactor: defer.ensureDeferred(run(reactor, host, port, user, password, command)))


if __name__ == "__main__":
    main()
