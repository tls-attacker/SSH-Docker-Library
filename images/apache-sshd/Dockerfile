# Dockerfile for Apache MINA SSHD (pure-Java SSH client and server library).
#
# The Maven artifact org.apache.sshd:sshd-core is the implementation under
# test; Server.java is only the thin application around it. The automated
# client is MINA SSHD's own command line client (sshd-cli), see below.
ARG VERSION_JAVA=21

# hadolint ignore=DL3049
FROM maven:3-eclipse-temurin-21 AS apache-sshd-builder
WORKDIR /build
ARG VERSION
COPY files/pom.xml files/Server.java ./
RUN sed -i "s/SSHD_VERSION/${VERSION}/" pom.xml && \
    mkdir -p src/main/java && mv Server.java src/main/java/ && \
    mvn -q -B package dependency:copy-dependencies -DoutputDirectory=target/lib && \
    mkdir -p /out && cp -r target/lib /out/lib && \
    cp target/apache-sshd-image-1.0.jar /out/app.jar

# hadolint ignore=DL3049
FROM eclipse-temurin:21-jre AS apache-sshd-base
WORKDIR /app
COPY --from=apache-sshd-builder /out /app

# Server image
FROM apache-sshd-base AS apache-sshd-server
ARG USERNAME=sshattacker
ARG PASSWORD=secret
ARG AUTHORIZED_KEYS_FILE=authorized_keys
COPY "files/${AUTHORIZED_KEYS_FILE}" "authorized_keys"
ARG VERSION
LABEL ssh.implementation.name="apache-sshd" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="server"
ENV SSH_USERNAME="${USERNAME}" SSH_PASSWORD="${PASSWORD}"
ENTRYPOINT [ "java", "-cp", "/app/app.jar:/app/lib/*", "Server" ]
EXPOSE 22

# Automated client: Apache MINA SSHD's own command line client (sshd-cli, class
# org.apache.sshd.cli.client.SshClientMain), run by bin/ssh.sh of the official
# binary distribution apache-sshd-<VERSION>.tar.gz as Apache ships it (launcher
# unchanged; lib/ unchanged unless VERSION_BC adds Bouncy Castle, see below). files/automated/login.exp
# only starts it as `ssh.sh -p port -w password user@host command` and answers
# its one host key prompt, see README.md.
# hadolint ignore=DL3049
FROM maven:3.9-eclipse-temurin-${VERSION_JAVA} AS apache-sshd-automated-download
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
ARG VERSION
WORKDIR /download
# Maven Central publishes a SHA-1 (not a SHA-512) next to the archive
RUN base="https://repo1.maven.org/maven2/org/apache/sshd/apache-sshd/${VERSION}/apache-sshd-${VERSION}.tar.gz" && \
    curl -fsSL -o apache-sshd.tar.gz "${base}" && \
    echo "$(curl -fsSL "${base}.sha1")  apache-sshd.tar.gz" | sha1sum -c - && \
    mkdir -p /opt/apache-sshd && tar xzf apache-sshd.tar.gz --strip-components=1 -C /opt/apache-sshd
# Apache's distribution ships without Bouncy Castle, an optional dependency of sshd-core (pom). sshd-core's ML-KEM
# (mlkem768x25519-sha256) and sntrup761x25519-sha512 key exchanges are implemented on Bouncy Castle only and are not
# offered without it. VERSION_BC (set for the current client in compose.yml) adds bcprov-jdk18on to lib/, which
# bin/ssh.sh puts on the classpath with all other jars there.
ARG VERSION_BC=""
RUN if [ -n "${VERSION_BC}" ]; then \
      base="https://repo1.maven.org/maven2/org/bouncycastle/bcprov-jdk18on/${VERSION_BC}/bcprov-jdk18on-${VERSION_BC}.jar" && \
      curl -fsSL -o "/opt/apache-sshd/lib/bcprov-jdk18on-${VERSION_BC}.jar" "${base}" && \
      echo "$(curl -fsSL "${base}.sha1")  /opt/apache-sshd/lib/bcprov-jdk18on-${VERSION_BC}.jar" | sha1sum -c -; \
    fi

FROM eclipse-temurin:${VERSION_JAVA}-jre AS apache-sshd-client-automated
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
RUN apt-get update && apt-get install -y --no-install-recommends expect && rm -rf /var/lib/apt/lists/*
COPY --from=apache-sshd-automated-download /opt/apache-sshd /opt/apache-sshd
COPY files/automated/login.exp /usr/local/bin/
# sshd-cli stores accepted keys in ~/.ssh/known_hosts but, unlike OpenSSH, does not create ~/.ssh: an empty one is there
RUN mkdir -m 700 /root/.ssh
# JVM start-up only, no SSH behaviour: the same jars run the same code. The learner expects the client's version
# string within 50 ms of the TCP connect; with ssh.sh's defaults (-server -Xms128M -Xmx512M) sshd-cli missed that in
# all setup attempts when 12 SULs started at once (v7.1 smoke, 2026-12-03). JAVA_OPTS (documented by ssh.sh, it
# replaces those defaults) sets a small heap and no C2 compiler; an AppCDS archive, recorded by one connection to a
# local listener at build time, saves loading and verifying sshd's classes between connect and version string.
COPY files/automated/cds-training.exp /tmp/
ENV JAVA_OPTS="-Xmx64m -XX:+UseSerialGC -XX:TieredStopAtLevel=1"
RUN (expect /tmp/cds-training.exp 22222 &) && sleep 1 && \
    JAVA_OPTS="${JAVA_OPTS} -XX:ArchiveClassesAtExit=/opt/apache-sshd/sshd-cli.jsa" \
      /opt/apache-sshd/bin/ssh.sh -p 22222 -w x -o StrictHostKeyChecking=no x@127.0.0.1 pwd || true; \
    test -s /opt/apache-sshd/sshd-cli.jsa && rm -f /tmp/cds-training.exp /root/.ssh/known_hosts
ENV JAVA_OPTS="${JAVA_OPTS} -XX:SharedArchiveFile=/opt/apache-sshd/sshd-cli.jsa"
ARG VERSION
LABEL ssh.implementation.name="apache-sshd" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# sshd-cli never asks about an unknown host key (it accepts and stores it); ACCEPT_HOSTKEY answers its prompt for a
# changed key, see README.md
LABEL ssh.client.accept-hostkey="yes,no"
ENTRYPOINT ["expect", "/usr/local/bin/login.exp"]
