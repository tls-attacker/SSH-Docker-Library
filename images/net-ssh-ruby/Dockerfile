# Dockerfile for Net::SSH, the pure-Ruby SSH client library (net-ssh gem).
#
# Net::SSH is a client library without a client program, so this family has
# only an automated client. files/client.rb is the thin application around the
# gem.
ARG VERSION_RUBY=3.4

# Automated client: files/client.rb logs in with a password, runs one command
# and answers the host key prompt as ACCEPT_HOSTKEY says.
FROM ruby:${VERSION_RUBY}-slim AS net-ssh-ruby-client-automated
WORKDIR /usr/src
ARG VERSION
RUN gem install --no-document net-ssh -v "${VERSION}"
COPY files/client.rb /usr/src/
LABEL ssh.implementation.name="net-ssh-ruby" \
      ssh.implementation.version="${VERSION}" \
      ssh.implementation.type="client-automated"
# answers the host key prompt as ACCEPT_HOSTKEY says, see README.md
LABEL ssh.client.accept-hostkey="yes,once,no"
ENTRYPOINT ["ruby", "/usr/src/client.rb"]
