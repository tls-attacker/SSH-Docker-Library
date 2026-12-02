# Dockerfile for Apache MINA SSHD (pure-Java SSH client and server library).
#
# The Maven artifact org.apache.sshd:sshd-core is the implementation under
# test; Server.java is only the thin application around it, as
# files/automated/MinaSshdClient.java is for the automated client.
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

# Automated client: files/automated/MinaSshdClient.java logs in with a
# password, runs one command and answers the host key prompt as ACCEPT_HOSTKEY
# says. Its own pom.xml resolves sshd-core with the slf4j-simple 1.7 binding
# that matches sshd-core's slf4j 1.7 API (a 2.x binding stays silent with it,
# so MINA would not log why it drops a connection).
# hadolint ignore=DL3049
FROM maven:3.9-eclipse-temurin-${VERSION_JAVA} AS apache-sshd-automated-builder
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
WORKDIR /usr/src
ARG VERSION
COPY files/automated/pom.xml /usr/src/
RUN mvn -q dependency:copy-dependencies -Dsshd.version=${VERSION} -DincludeScope=runtime -DoutputDirectory=/usr/src/lib
COPY files/automated/MinaSshdClient.java /usr/src/
RUN javac -cp "lib/*" -d classes MinaSshdClient.java

FROM eclipse-temurin:${VERSION_JAVA}-jre AS apache-sshd-client-automated
WORKDIR /usr/src
COPY --from=apache-sshd-automated-builder /usr/src/lib /usr/src/lib
COPY --from=apache-sshd-automated-builder /usr/src/classes /usr/src/classes
ARG VERSION
LABEL ssh.implementation.name="apache-sshd" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
# a short-lived client: a small heap and no JIT warm-up keep the start fast; MINA logs warnings and errors only
ENTRYPOINT ["java", "-Xmx64m", "-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1", "-Dorg.slf4j.simpleLogger.defaultLogLevel=warn", "-cp", "/usr/src/classes:/usr/src/lib/*", "MinaSshdClient"]
