# Dockerfile for Net::SSH::Perl, the Perl SSH client library.
#
# Net::SSH::Perl is a client library without a client program, so this family
# has only an automated client. files/client.pl is the thin application around
# the CPAN distribution.
ARG VERSION_PERL=5.40

# Automated client: files/client.pl logs in with a password, runs one command
# and answers the host key prompt as ACCEPT_HOSTKEY says.
FROM perl:${VERSION_PERL} AS net-ssh-perl-client-automated
WORKDIR /usr/src
ARG VERSION
RUN apt-get update && apt-get install -y --no-install-recommends libgmp-dev && rm -rf /var/lib/apt/lists/* \
    && cpanm --notest --quiet "Net::SSH::Perl@${VERSION}"
COPY files/client.pl /usr/src/
LABEL ssh.implementation.name="net-ssh-perl" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["perl", "/usr/src/client.pl"]
