# Dockerfile for SSH.NET (Renci.SshNet), the .NET SSH client library.
#
# SSH.NET implements the client side only, so this family has no server image.
# Program.cs is the thin application around the NuGet package, as
# files/automated/Program.cs is for the automated client.
ARG VERSION_DOTNET=9.0

# hadolint ignore=DL3049
FROM mcr.microsoft.com/dotnet/sdk:8.0 AS ssh-net-builder
WORKDIR /build
ARG VERSION
COPY files/client.csproj files/Program.cs ./
RUN sed -i "s/SSHNET_VERSION/${VERSION}/" client.csproj && \
    dotnet publish client.csproj -c Release -o /out

# Client image
FROM mcr.microsoft.com/dotnet/runtime:8.0 AS ssh-net-client
WORKDIR /app
COPY --from=ssh-net-builder /out /app
COPY files/id_rsa /root/.ssh/id_rsa
RUN chmod 600 /root/.ssh/id_rsa
ARG VERSION
LABEL ssh.implementation.name="ssh-net" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client"
ENTRYPOINT [ "/app/sshnet-client" ]

# Automated client: files/automated/Program.cs logs in with a password, runs one
# command and answers the host key prompt as ACCEPT_HOSTKEY says. SSH.NET has no
# known_hosts support, so the harness checks plain entries as OpenSSH does.
# hadolint ignore=DL3049
FROM mcr.microsoft.com/dotnet/sdk:${VERSION_DOTNET} AS ssh-net-automated-builder
WORKDIR /usr/src
ARG VERSION
COPY files/automated/SshNetClient.csproj /usr/src/
RUN dotnet restore -p:SshNetVersion=${VERSION}
COPY files/automated/Program.cs /usr/src/
RUN dotnet publish -c Release --no-restore -p:SshNetVersion=${VERSION} -o /usr/src/out

FROM mcr.microsoft.com/dotnet/runtime:${VERSION_DOTNET} AS ssh-net-client-automated
WORKDIR /usr/src
COPY --from=ssh-net-automated-builder /usr/src/out /usr/src/out
ARG VERSION
LABEL ssh.implementation.name="ssh-net" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
# a short-lived client: tiered compilation keeps the start fast
ENV DOTNET_TieredPGO=0 DOTNET_TC_QuickJitForLoops=1 DOTNET_CLI_TELEMETRY_OPTOUT=1
ENTRYPOINT ["dotnet", "/usr/src/out/SshNetClient.dll"]
