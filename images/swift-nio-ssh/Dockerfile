# Dockerfile for SwiftNIO SSH (apple/swift-nio-ssh), the SSH implementation of
# SwiftNIO.
#
# SwiftNIO SSH is a library without a client program, so this family has only
# an automated client. files/Sources/NIOSSHClient/main.swift, which follows
# swift-nio-ssh's NIOSSHClient example, is the thin application around it.
ARG VERSION_SWIFT=6.2

# hadolint ignore=DL3049
FROM swift:${VERSION_SWIFT}-noble AS swift-nio-ssh-builder
WORKDIR /usr/src
ARG VERSION
# compiling swift-nio and swift-crypto takes a lot of memory per job; bound the parallelism
ARG SWIFT_BUILD_JOBS=2
COPY files/Package.swift /usr/src/
RUN NIOSSH_VERSION=${VERSION} swift package resolve
COPY files/Sources /usr/src/Sources
RUN NIOSSH_VERSION=${VERSION} swift build -c release -j ${SWIFT_BUILD_JOBS} --static-swift-stdlib \
    && cp "$(NIOSSH_VERSION=${VERSION} swift build -c release --show-bin-path)/NIOSSHClient" /usr/src/NIOSSHClient

# Automated client: logs in with a password, runs one command and answers the
# host key prompt as ACCEPT_HOSTKEY says. SwiftNIO SSH has no known_hosts
# support, so the harness checks plain entries as OpenSSH does.
FROM ubuntu:noble AS swift-nio-ssh-client-automated
COPY --from=swift-nio-ssh-builder /usr/src/NIOSSHClient /usr/local/bin/NIOSSHClient
ARG VERSION
LABEL ssh.implementation.name="swift-nio-ssh" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["/usr/local/bin/NIOSSHClient"]
