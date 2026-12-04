ARG VERSION_PYTHON=3.11.5

# hadolint ignore=DL3049
FROM python:${VERSION_PYTHON} AS paramiko-base
SHELL ["/bin/bash", "-o", "pipefail", "-c"]

WORKDIR /usr/src
RUN /usr/local/bin/python -m pip install --upgrade pip &&  \
    pip install --no-cache-dir six==1.16.0 click==8.1.3

ARG VERSION
RUN pip install --no-cache-dir paramiko==${VERSION}

# Client image
FROM paramiko-base AS paramiko-client
ARG VERSION
COPY paramiko-client-script.py paramiko-client-script-pubkey.py /usr/src/

# Add publickey support to all versions from 2.8.0 on (sort -V: with -g, 2.10/2.11 compared below 2.8 and 3.x+
# kept the script without it)
RUN if printf '%s\n%s\n' "2.8.0" "${VERSION}" | sort -c -V; then \
        rm paramiko-client-script.py && mv paramiko-client-script-pubkey.py paramiko-client-script.py; \
    fi
ARG DOTSSH=dotssh-client
COPY "${DOTSSH}" /usr/src/.ssh

LABEL ssh.implementation.name="paramiko" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["python", "paramiko-client-script.py"]

# Automated client: the password script for every version, with paramiko's default connect options (no keys exist in
# ~/.ssh and there is no agent, so the password is the only credential). The publickey script of the client image retries every failed connect without the key, i.e. opens a second
# connection to the server after any protocol error, which makes state learning nondeterministic.
FROM paramiko-base AS paramiko-client-automated
COPY paramiko-client-script.py /usr/src/
ARG VERSION
LABEL ssh.implementation.name="paramiko" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["python", "paramiko-client-script.py"]
