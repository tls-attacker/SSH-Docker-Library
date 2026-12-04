# Dockerfile for Twisted Conch (the SSH implementation inside Twisted).
#
# Twisted is the implementation under test; server.py is only the thin
# application around it, and `conch` is Twisted's own client program.
# files/automated_client.py is the thin application of the automated client.
ARG VERSION_PYTHON_AUTOMATED=3.13

# hadolint ignore=DL3049
FROM python:3.12-slim AS twisted-conch-base
WORKDIR /app
ARG VERSION
RUN pip install --no-cache-dir "twisted[conch]==${VERSION}"

# Server image
FROM twisted-conch-base AS twisted-conch-server
ARG USERNAME=sshattacker
ARG PASSWORD=secret
ARG AUTHORIZED_KEYS_FILE=authorized_keys
COPY files/server.py files/ssh_host_key* ./
COPY "files/${AUTHORIZED_KEYS_FILE}" "authorized_keys"
ARG VERSION
LABEL ssh.implementation.name="twisted-conch" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="server"
ENV SSH_USERNAME="${USERNAME}" SSH_PASSWORD="${PASSWORD}"
ENTRYPOINT [ "python", "/app/server.py" ]
EXPOSE 22

# Client image
FROM twisted-conch-base AS twisted-conch-client
COPY files/id_rsa /root/.ssh/id_rsa
RUN chmod 600 /root/.ssh/id_rsa
ARG VERSION
LABEL ssh.implementation.name="twisted-conch" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client"
ENTRYPOINT [ "conch" ]

# Automated client: files/automated_client.py logs in with a password, runs one
# command and answers the host key prompt as ACCEPT_HOSTKEY says. It runs on
# Python 3.13, the release the learning results with it were obtained on, not
# on the 3.12 of the server and plain client.
# hadolint ignore=DL3049
FROM python:${VERSION_PYTHON_AUTOMATED}-slim AS twisted-conch-client-automated
WORKDIR /usr/src
ARG VERSION
RUN pip install --no-cache-dir "twisted[conch]==${VERSION}"
COPY files/automated_client.py /usr/src/
LABEL ssh.implementation.name="twisted-conch" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["python", "/usr/src/automated_client.py"]
