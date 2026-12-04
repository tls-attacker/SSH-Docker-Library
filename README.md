# SSH Docker Library

## Quickstart

First, you need to decide which SSH server you want to start.
You can get a list of supported services using the following command:

    $ docker compose config --services
    openssh-7.0p1
    openssh-7.1p1
    openssh-7.1p2
    openssh-7.2p1
    openssh-7.2p2
    openssh-7.3p1
    [...]

Now, you can start start a service:

    $ docker compose up openssh-7.2p1 --build --detach
    [+] Running 1/1
    ⠿ Container ssh-docker-library-openssh-7.2p1-1  Started

To connect to it from the docker host, you need to know which port on the host machine is mapped to the SSH port (22) of the container:

    $ docker compose port openssh-7.2p1 22
    0.0.0.0:22203

After determining the correct port, you can connect to the SSH server using the `ssh` command from the docker host:

    $ ssh -p 22203 sshattacker@172.17.0.1
    The authenticity of host '[172.17.0.1]:22203 ([172.17.0.1]:22203)' can't be established.
    ED25519 key fingerprint is SHA256:G3hVr1Zn4TpUoyd5zqqdn55zgpLUa2UV7V3w1+9KRUQ.
    This key is not known by any other names
    Are you sure you want to continue connecting (yes/no/[fingerprint])?

## Covered implementations

Generated from the per-image `specs.json` files; regenerate together with
`compose.yml` via `tools/generate_compose_config.py`. "automated" is the
non-interactive client described in [Automated clients](#automated-clients).

| Directory | Roles | Server versions | Client versions | Automated client versions | Newest | Upstream |
|---|---|---|---|---|---|---|
| `apache-sshd` | server/automated | 9 | 0 | 2 | `2.20.1` | https://mina.apache.org/sshd-project/ |
| `asyncssh` | server/client/automated | 58 | 40 | 40 | `2.24.2` | https://asyncssh.readthedocs.io/en/latest/ |
| `bitvise` | server/client | 54 | 54 | 0 | `9.43` | https://www.bitvise.com/index |
| `dropbear` | server/client/automated | 69 | 69 | 69 | `2026.94` | https://matt.ucc.asn.au/dropbear/CHANGES |
| `erlang-ssh` | server/client/automated | 152 | 153 | 153 | `29.1.3` | https://www.erlang.org/doc/man/ssh.html |
| `go-crypto-ssh` | server/client/automated | 10 | 11 | 12 | `0.59.0` | https://pkg.go.dev/golang.org/x/crypto/ssh |
| `jsch` | automated | 0 | 0 | 1 | `2.28.8` | https://github.com/mwiede/jsch |
| `libssh` | server/client/automated | 24 | 24 | 24 | `0.12.2` | https://www.libssh.org/files/ |
| `libssh-0.7.x-0.8.x` | server | 18 | 0 | 0 | `0.8.9` | https://www.libssh.org/files/ |
| `libssh2` | client | 0 | 7 | 0 | `1.11.1` | https://libssh2.org/ |
| `libssh_mbedTLS` | server | 15 | 0 | 0 | `0.12.2` | https://git.libssh.org/projects/libssh.git/ |
| `net-ssh-perl` | automated | 0 | 0 | 1 | `2.144` | https://metacpan.org/dist/Net-SSH-Perl |
| `net-ssh-ruby` | automated | 0 | 0 | 2 | `8.2.0` | https://github.com/net-ssh/net-ssh |
| `node-ssh2` | server/client | 10 | 10 | 0 | `1.17.0` | https://github.com/mscdex/ssh2 |
| `openssh` | server/client/automated | 29 | 30 | 30 | `10.6p2` | https://www.openssh.com/releasenotes.html |
| `openssh-7.x` | server/client | 10 | 10 | 0 | `7.9p1` | https://www.openssh.com/releasenotes.html |
| `paramiko` | client/automated | 0 | 37 | 37 | `5.1.0` | https://docs.paramiko.org/en/stable/api/client.html |
| `phpseclib` | client | 0 | 10 | 0 | `4.0.3` | https://github.com/phpseclib/phpseclib |
| `pkix-ssh` | server/client | 15 | 15 | 0 | `18.0.2` | https://roumenpetrov.info/secsh/ |
| `putty` | client | 0 | 15 | 0 | `0.85` | https://www.chiark.greenend.org.uk/~sgtatham/putty/latest.html |
| `russh` | server/client/automated | 54 | 55 | 28 | `0.65.4` | https://github.com/warp-tech/russh |
| `ssh-net` | client/automated | 0 | 11 | 2 | `2026.0.1` | https://github.com/sshnet/SSH.NET |
| `sshd-lite` | server | 79 | 0 | 0 | `1.55.4` | https://github.com/jpillora/sshd-lite |
| `swift-nio-ssh` | automated | 0 | 0 | 2 | `0.15.3` | https://github.com/apple/swift-nio-ssh |
| `termius` | automated | 0 | 0 | 1 | `10.4.1` | https://termius.com/ |
| `tinyssh` | server | 38 | 0 | 0 | `20261101` | https://github.com/janmojzis/tinyssh |
| `twisted-conch` | server/client/automated | 10 | 10 | 2 | `26.10.0` | https://github.com/twisted/twisted |
| `wolfssh` | server/client/automated | 16 | 16 | 16 | `1.6.0` | https://www.wolfssl.com/docs/wolfssh-changelog/ |

Not covered, and why:

* **Tera Term/TTSSH, WinSCP, the Bitvise client and the mobile clients** are
  Windows- or Android-only and cannot be built in a Linux container, even
  though OpenSSH's compatibility table carries rows for several of them.
* **HPN-SSH** ships its releases as patch sets against OpenSSH; the portable
  repository carries only development branches and markers, with no release
  tag or tarball scheme a version could be pinned to.
* **lsh** last released in 2013 and needs `liboop` and a nettle 2.x that are
  no longer packaged on any current base image.

## Building

You can easily build the different Docker images using [docker compose](https://docs.docker.com/compose/):

    $ docker compose up openssh-7.2p1

To modify the build, you can edit the [`docker-compose.yml` configuration file](https://docs.docker.com/compose/compose-file/) (or rather [add a `docker-compose.override.yml`](https://docs.docker.com/compose/extends/#multiple-compose-files) file).
For more details, please refer to the official Docker documentation.

Alternatively, you can also use `docker build` directly:

    $ docker build --tag openssh:7.2p1 --build-arg VERSION=7.2p1 images/openssh-7.x/
    Sending build context to Docker daemon  11.78kB
    Step 1/27 : FROM alpine:latest AS openssh-downloader
     ---> 9c6f07244728
    [...]

### Build Arguments

The docker images can be customized by [variables that can be overridden at build-time](https://docs.docker.com/engine/reference/commandline/build/#set-build-time-variables---build-arg):

| Build-Time Variable | Default Value   | Description                                                                                                                            |
| ------------------- | --------------- | -------------------------------------------------------------------------------------------------------------------------------------- |
| `USERNAME`          | `sshattacker`   | SSH username                                                                                                                           |
| `PASSWORD`          | `secret`        | SSH password (if password authentication is supported by the server)                                                                   |
| `DOTSSH`            | `dotssh-server` | Path to directory in Docker build context that is used as user configuration directory. This is `dotssh-client` for client containers. |
| `WITH_NONE_CIPHER`  | `1`             | Whether to apply patch to enable the `none` cipher, set to `0` to disable _(OpenSSH only)_                                             |
| `DEBUG_KEX`         | `1`             | Whether OpenSSH prints its key exchange (keys, shared secret) to stderr, set to `0` to disable _(`images/openssh` only)_               |

## Example

Here is how to build everything and then to connect to each server with each key.

:warning: NOTE: There is a bug that prevents all images from being built at the same time (see <https://github.com/docker/compose/issues/9837>). It can be helpful to build in batches, for example with `docker compose config --services | xargs --max-args=5 --max-procs=1 docker compose build`.

    $ docker compose up --build
    $ for service in $(docker compose config --services); do port="$(docker compose port "$service" 22 | cut -f2 -d:)"; for key in id_rsa id_ecdsa id_ed25519; do ssh -i "$key" -p "$port" -o StrictHostKeyChecking=no -o PasswordAuthentication=no sshattacker@172.17.0.1 echo "$service: login succeeded using $key" || echo "$service: login failed using $key"; done; done

Note that the client containers are put into the profile `client` and not started automatically. They can be used to access SSH servers in several ways.

    $ docker compose --profile client build
    $ docker run -u sshattacker --add-host=host.docker.internal:host-gateway -ti --rm rub-nds/openssh-client:9.0p1 host.docker.internal -p 22320
    $ docker run -u sshattacker --network=host -ti --rm rub-nds/openssh-client:9.0p1 localhost -p 22320
    $ docker run -u sshattacker --network=ssh-docker-library_default -ti --rm rub-nds/openssh-client:9.0p1 ssh-docker-library-openssh-server-9.0p1-1

| SSH-Client implementation | Commandline parameter specification                                                                                                |
| ------------------------- | ---------------------------------------------------------------------------------------------------------------------------------- |
| asyncssh                  | [--host host] [--port portnummer] [--username username] [--password password] [--command command] -o(print output) -e(print error) |
| bitvise                   | [login@]hostname -pw=password -port=portnum                                                                                        |
| dropbear                  | [-Tt] [-p port] [-i id] [-L l:h:r] [-R l:h:r] [-l user] host [command]                                                             |
| erlang-ssh                | ip port user password command                                                                                                      |
| libssh                    | [login@]hostname [-l user] [-p port] [-T proxycommand]                                                                             |
| openssh                   | [login@]hostname [-l login_name] [-p port] [-i identity_file]                                                                      |
| paramiko                  | [--host host] [--port portnum] [--username username] [--password password] [--command command] -o(print output) -e(print error)    |
| puttylinux                | [login@]hostname [-P port] [-pw password]                                                                                          |
| russh                     | host:port --username username --password password                                                                                  |
| wolfssh                   | [-h host] [-p port] [-u username] [-p &lt;password&gt;] [-i filename filename for the user's private key]                          |

## Automated clients

Some client implementations have an automated variant (image `rub-nds/<name>-client-automated`, label
`ssh.implementation.type=client-automated`, compose profile `client-automated`). It is non-interactive: it logs in
with the given password, runs one command and exits, so it can be driven from scripts and test harnesses.

    $ docker compose --profile client-automated build openssh-client-automated-10.6p1
    $ docker run --rm --network=host rub-nds/openssh-client-automated:10.6p1 127.0.0.1 22203 sshattacker secret pwd

| Automated client | Arguments                                                                                       |
| ---------------- | ----------------------------------------------------------------------------------------------- |
| apache-sshd      | `host port user password [command]`                                                             |
| asyncssh         | `-H host -p port -u user -P password -c command [-o] [-e]` (`-o`/`-e` print output/errors)      |
| dropbear         | `host port user password [command]`                                                             |
| erlang-ssh       | `host port user password command`                                                               |
| go-crypto-ssh    | `-host host -port port -username user -password password [-command command]`                    |
| jsch             | `host port user password [command]`                                                             |
| libssh           | `host port user password command`                                                               |
| net-ssh-perl     | `host port user password [command]`                                                             |
| net-ssh-ruby     | `host port user password [command]`                                                             |
| openssh          | `host port user password [command]`                                                             |
| paramiko         | `-H host -P port -u user -p password -c command [-o] [-e]` (the `client` image is scripted too) |
| russh            | `-u user -p password --port port host command...` (only offers `ecdh-sha2-nistp521`)            |
| ssh-net          | `host port user password [command]`                                                             |
| swift-nio-ssh    | `host port user password [command]`                                                             |
| termius          | `host port user password [command]` (command ignored, see [Termius](#termius))                  |
| twisted-conch    | `host port user password [command]`                                                             |
| wolfssh          | `host port user password command`                                                               |

An automated client is built for every entry of `clientVersions` in the image's `specs.json`, unless the optional
`automatedClientVersions` list narrows it down. russh uses this: its automated client is the `client_exec_simple`
example patched by `images/russh/password-client.patch`, which applies to the releases 0.50.1 to 0.62.7 only; 0.65.4
is built with `password-client-0.65.patch` (build argument `PATCH`), the same change for the `check_server_key` of
0.65.

JSch, Net::SSH (Ruby), Net::SSH::Perl and SwiftNIO SSH are libraries without a client program, and Termius is a
desktop app: their directories have only an automated client (`"client": false`, `"automatedClient": true`, versions
in `automatedClientVersions`). For a library, the automated client is the project's own example or documented usage,
changed only where it has to be (credentials and command from the command line, no interactive prompts, host keys
checked against `known_hosts` as `ACCEPT_HOSTKEY` says, see below); each file names its source at its top:

| Automated client | Upstream source the harness follows                                                                    |
| ---------------- | ------------------------------------------------------------------------------------------------------ |
| apache-sshd      | no harness: MINA SSHD's command line client (`sshd-cli`), `bin/ssh.sh` of the binary distribution      |
| asyncssh         | `examples/simple_client.py`                                                                            |
| go-crypto-ssh    | `ExampleDial` in `ssh/example_test.go`                                                                 |
| jsch             | `examples/Exec.java`                                                                                   |
| net-ssh-ruby     | the synopsis of the README                                                                             |
| paramiko         | the `SSHClient` usage of its documentation (5.x ships no demos)                                         |
| russh            | `russh/examples/client_exec_simple.rs`, patched (password authentication as in `sftp_client.rs`)       |
| ssh-net          | the examples of `docfx/examples.md` ("Verify host identify", "Run a command")                          |
| swift-nio-ssh    | `Sources/NIOSSHClient` (its `InteractivePasswordPromptDelegate.swift` unchanged)                        |
| twisted-conch    | `docs/conch/howto/listings/echoclient_ssh.py`                                                          |

One addition beyond that: the go-crypto-ssh client also offers `diffie-hellman-group-exchange-sha256`, which
x/crypto implements and counts as secure but leaves out of its default key exchange list. It is appended after the
unchanged default list, so the DH group exchange can be learned with this client too (the learner pins the method).

The password is the only credential: the images hold no client keys and no agent, and each client keeps its default
order of authentication methods (where the library tries `none`, `publickey` or `keyboard-interactive` by default, it
still does; keyboard-interactive password prompts are answered with the password where the library does so itself).
How the channel and the connection are closed is the example's. Net::SSH::Perl ends its identification string with LF
only, not CR LF.

`sshd-cli` runs with `JAVA_OPTS="-Xmx64m -XX:+UseSerialGC -XX:TieredStopAtLevel=1"` (instead of `ssh.sh`'s
`-server -Xms128M -Xmx512M`) and an AppCDS archive recorded at build time by one connection to a local listener
(`files/automated/cds-training.exp`). Both only shorten the JVM start-up, the jars and code paths are the
distribution's: a learner expects the client's version string within 50 ms of the TCP connect, which `ssh.sh`'s
defaults missed when several clients started at once.

The `paramiko-client` image is a scripted client, too, but from 2.8.0 on it runs the publickey script, which retries a
failed connect without the key, i.e. opens a second connection to the server. `paramiko-client-automated` runs the
password script for every version.

### Termius

`images/termius` automates the Termius desktop app (Electron; SSH through Termius' own libssh2 fork in
`@termius/libtermius`). There is only an automated image, built from the Linux package:

    $ docker compose --profile client-automated build termius-client-automated-10.4.1
    $ docker run --rm --network=host rub-nds/termius-client-automated:10.4.1 127.0.0.1 22203 sshattacker secret

- Termius runs under Xvfb with a D-Bus session and an unlocked gnome-keyring (it keeps its vault key there). It
  refuses to start without `SHELL` set, which the entry point takes care of.
- No Termius account is needed: the connection is opened with an `ssh://user@host:port` deep link, handed to the
  running app by a second invocation. The sign-in screen stays up and is hidden.
- `termius_driver.py` drives the connection wizard through the DevTools protocol of the renderer (no screen
  coordinates): it confirms the username, answers the host key prompt as `ACCEPT_HOSTKEY` says and types the
  password (at most `TERMIUS_PASSWORD_PROMPTS`, default 3, times). Termius has no "accept once" for a *changed*
  key, so `once` replaces it like `yes`.
- `/root/.ssh/known_hosts` is imported with Termius' own Import action of the Known Hosts screen before connecting
  (Termius encrypts its known hosts in IndexedDB, so they cannot be written from outside). The import keeps only the
  first key of each host and takes comment lines for hosts, so seed one key per host pattern without comments.
- In turn, the driver mirrors Termius' decrypted trust store (its Redux state) into `/root/.ssh/known_hosts` while it
  runs, as `hostnames key` lines in Termius' order, rewriting the file only when that differs. Seeded as above, the
  mirror is byte for byte the seeded file; accepting ("Add and continue") or replacing a key changes it, accepting once
  or rejecting does not. A watcher of `known_hosts` (SSH-State-Learner's FILES observation) thus sees Termius' trust
  store change as it sees OpenSSH's.
- The driver watches Termius' TCP connection to `host:port` (in `/proc`) and exits once it is closed: 0 if there was
  one, 1 otherwise. The command argument is ignored, the terminal only renders to a canvas. `TERMIUS_TIMEOUT`
  (seconds, default 120) bounds the run, `TERMIUS_DEBUG=1` logs every screen of the wizard.
- Terminal log (`TERMINAL_LOG`): if set, the driver appends every byte Termius hands to its terminal emulator
  (xterm.js, by wrapping its `write` in the renderer) to that file, the counterpart of a CLI client's writes to its
  tty for SSH-State-Learner's TERMINAL observation. The hook is in place before Termius connects. Only the terminal
  is covered: the free app shows no banner, debug or disconnect message anywhere (checked with 10.4.1), and it does
  not write extended data (stderr) to the terminal.
- Termius publishes only its latest release. The build uses `images/termius/debs/Termius-<VERSION>.deb` if it is
  there (git-ignored, keep the package to rebuild a version) and otherwise downloads the current one; it fails if
  that is not `VERSION`.
- About 1.5 s from container start to a running app and 570 MiB of memory per container.

### Client learning images

`build-client-learning-images.sh` builds exactly the automated client images that SSH-State-Learner's campaign
configuration pins (`--client-sul`/`--client-sul-version` in `../experiments/learning/client/*.args`, or `ARGS_DIR`),
under exactly the pinned tags. A pinned version with a suffix (e.g. `5.1.0-hostkey`) is built from the compose service
of its base version (`paramiko-client-automated-5.1.0`) and tagged with the full pinned version only, so base tags
that other configurations use are never overwritten. OpenSSH is built with `DEBUG_KEX=0`. `--dry-run` prints the
`docker build` commands, further arguments restrict it to the given `--client-sul` values.

### Host key prompt (`ACCEPT_HOSTKEY`)

When a client meets a host key it does not know, it either asks the user (trust on first use) or decides on its own.
The automated clients that carry the label `ssh.client.accept-hostkey` take that decision from the environment
variable `ACCEPT_HOSTKEY`, so that runs can cover accepting and rejecting an unknown server:

| `ACCEPT_HOSTKEY` | Unknown host key                                                         |
| ---------------- | ------------------------------------------------------------------------ |
| `yes`            | accept it and store it in `/root/.ssh/known_hosts`                       |
| `once`           | accept it for this connection only, `known_hosts` is left unchanged      |
| `no`             | reject it, the client does not log in                                    |
| _(unset)_        | as the image always behaved, see the last column below                  |

Keys already in `/root/.ssh/known_hosts` are trusted without asking, whatever the variable says (except by wolfSSH,
which has no known hosts), so a known server can be set up by putting a `known_hosts` file into the container
(mount it, or `docker cp` it before the start):

    $ docker run --rm -e ACCEPT_HOSTKEY=no -v "$PWD/known_hosts:/root/.ssh/known_hosts:ro" \
        rub-nds/openssh-client-automated:10.6p1 172.17.0.1 22203 sshattacker secret pwd

What happens with a key that _differs_ from the known one for the host is the client's own behaviour: OpenSSH and
Dropbear abort, for example, instead of asking, and so do the library clients (asyncssh, go-crypto-ssh, jsch,
net-ssh-perl, net-ssh-ruby, paramiko, russh, twisted-conch, by their libraries' own checks; ssh-net and swift-nio-ssh,
whose libraries keep no known hosts, by their harnesses' OpenSSH-like check); Termius replaces it unless
`ACCEPT_HOSTKEY=no`. MINA SSHD's `sshd-cli` is the other way round: it accepts and stores an unknown key without asking
and asks only about a changed one, so `ACCEPT_HOSTKEY` answers that question (with an empty `known_hosts`, `no` makes
no difference).
Not every client can do all three; the label lists what the image supports, and an unsupported value makes the client
exit with an error (wolfSSH treats every value but `no` as `once`):

| Image                          | `ssh.client.accept-hostkey` | How                                                                                     | Unset                 |
| ------------------------------ | --------------------------- | --------------------------------------------------------------------------------------- | --------------------- |
| apache-sshd-client-automated   | `yes,no`                    | expect answers `sshd-cli`'s prompt for a changed key; unknown keys are always stored    | host keys not checked |
| asyncssh-client(-automated)    | `once,no`                   | `validate_host_public_key` for unknown keys only; asyncssh never writes `known_hosts`   | host keys not checked |
| dropbear-client-automated      | `yes,no`                    | expect answers the `(y/n)` prompt; Dropbear always stores accepted keys                 | accepts and stores    |
| erlang-ssh-client-automated    | `yes,once,no`               | `silently_accept_hosts`, `save_accepted_host`, `user_interaction`                       | accepts and stores    |
| go-crypto-ssh-client-automated | `yes,once,no`               | `HostKeyCallback` on top of `knownhosts`                                                | host keys not checked |
| jsch-client-automated          | `yes,once,no`               | a `HostKeyRepository` on top of JSch's; the harness appends accepted keys               | host keys not checked |
| libssh-client-automated        | `yes,once,no`               | expect answers the trust and the store prompt separately                                | accepts and stores    |
| net-ssh-perl-client-automated  | `yes,once,no`               | `strict_host_key_checking` (stores accepted keys); `once` on a copy of `known_hosts`    | host keys not checked |
| net-ssh-ruby-client-automated  | `yes,once,no`               | `verify_host_key` `:accept_new` or `:always`; `once` on a copy of `known_hosts`         | host keys not checked |
| openssh-client-automated       | `yes,no`                    | expect answers the `(yes/no)` prompt; OpenSSH always stores accepted keys               | accepts and stores    |
| paramiko-client(-automated)    | `yes,once,no`               | `AutoAddPolicy`, `WarningPolicy` or `RejectPolicy`                                      | accepts and stores    |
| russh-client-automated         | `yes,once,no`               | `check_server_key` in `password-client*.patch`                                          | host keys not checked |
| ssh-net-client-automated       | `yes,once,no`               | `HostKeyReceived`; the harness reads and appends plain `known_hosts` entries            | host keys not checked |
| swift-nio-ssh-client-automated | `yes,once,no`               | server authentication delegate; the harness reads and appends plain entries             | host keys not checked |
| termius-client-automated       | `yes,once,no`               | the driver clicks Add and continue / Continue / Close (changed key: Replace / Cancel)   | accepts and stores    |
| twisted-conch-client-automated | `yes,once,no`               | answers the prompt of Conch's `KnownHostsFile`; `once` on a copy of `known_hosts`       | host keys not checked |
| wolfssh-client-automated       | `once,no`                   | `accept-hostkey.patch`; the example client keeps no known hosts                         | host keys not checked |

Erlang/OTP looks keys up by the server's IP address, not by the host name given to it, so its `known_hosts` entries
need the address. Twisted Conch looks hosts up without their port, so for a server on another port than 22 its
`known_hosts` needs an entry for the plain host, too.

Images without the label ignore `ACCEPT_HOSTKEY`. To find the ones that read it:

    $ docker images -f label=ssh.client.accept-hostkey

## Label

Each image is labeled with the following metadata:

| Label Key                    | Example   | Description                                         |
| ---------------------------- | --------- | --------------------------------------------------- |
| `ssh.implementation.name`    | `openssh` | Name of the SSH implementation                      |
| `ssh.implementation.version` | `9.0p1`   | Upstream version of the SSH implementation          |
| `ssh.implementation.type`    | `server`  | `server` for SSH server and `client` or `client-automated` for SSH client |
| `ssh.client.accept-hostkey`  | `yes,no`  | Only on clients that read `ACCEPT_HOSTKEY`: the values they support, see [Host key prompt](#host-key-prompt-accept_hostkey) |

You can filter the docker images with `docker images -f label=ssh.implementation.name` or `docker images -f label=ssh.implementation.type=server`, for example.
