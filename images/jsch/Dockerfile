# Dockerfile for JSch, as maintained in the mwiede fork (com.github.mwiede:jsch).
#
# JSch implements the client side only, and only as a library: there is no
# client program, so this family has only an automated client.
# files/JschClient.java is the thin application around the Maven artifact.
ARG VERSION_JAVA=21

# hadolint ignore=DL3049
FROM maven:3.9-eclipse-temurin-${VERSION_JAVA} AS jsch-builder
SHELL ["/bin/bash", "-o", "pipefail", "-c"]
WORKDIR /usr/src
ARG VERSION
RUN mvn -q dependency:copy -Dartifact=com.github.mwiede:jsch:${VERSION} -DoutputDirectory=/usr/src/lib
COPY files/JschClient.java /usr/src/
RUN javac -cp "lib/*" -d classes JschClient.java

# Automated client: files/JschClient.java logs in with a password, runs one
# command and answers the host key prompt as ACCEPT_HOSTKEY says.
FROM eclipse-temurin:${VERSION_JAVA}-jre AS jsch-client-automated
WORKDIR /usr/src
COPY --from=jsch-builder /usr/src/lib /usr/src/lib
COPY --from=jsch-builder /usr/src/classes /usr/src/classes
ARG VERSION
LABEL ssh.implementation.name="jsch" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
# a short-lived client: a small heap and no JIT warm-up keep the start fast
ENTRYPOINT ["java", "-Xmx64m", "-XX:+UseSerialGC", "-XX:TieredStopAtLevel=1", "-cp", "/usr/src/classes:/usr/src/lib/*", "JschClient"]
