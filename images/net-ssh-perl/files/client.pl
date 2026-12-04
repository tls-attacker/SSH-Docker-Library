#!/usr/bin/env perl
# Connects, authenticates with a password, runs one command in an exec channel, prints its output and disconnects.
#
# Usage: client.pl host port user password [command]
#
# Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it, keys
# are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for this
# connection only (once) or rejected (no). A key that differs from a known one for the host is always rejected.
use strict;
use warnings;
use File::Copy qw(copy);
use File::Path qw(make_path);
use File::Temp qw(tempfile);
use Net::SSH::Perl;

die "Usage: client.pl host port user password [command]\n" if @ARGV < 4;
my ($host, $port, $user, $password, $command) = @ARGV;
$command //= 'pwd';

my $known_hosts = "$ENV{HOME}/.ssh/known_hosts";
my $prompt = $ENV{ACCEPT_HOSTKEY};

# strict_host_key_checking "no" stores unknown keys, "yes" rejects them; a changed key fails either way
my ($strict, $file);
if (!defined $prompt) {
    # an empty store of its own: every key is unknown and accepted
    ($strict, $file) = ('no', (tempfile())[1]);
} elsif ($prompt eq 'yes') {
    make_path("$ENV{HOME}/.ssh");
    ($strict, $file) = ('no', $known_hosts);
} elsif ($prompt eq 'once') {
    # a copy takes the key that is trusted only this once
    my (undef, $copy) = tempfile();
    copy($known_hosts, $copy) if -e $known_hosts;
    ($strict, $file) = ('no', $copy);
} elsif ($prompt eq 'no') {
    ($strict, $file) = ('yes', $known_hosts);
} else {
    print STDERR "ACCEPT_HOSTKEY=$prompt is not supported by Net::SSH::Perl\n";
    exit 1;
}

$| = 1;
print "Trying to connect to: [host=$host, port=$port, username=$user]\n";
my $ssh = Net::SSH::Perl->new(
    $host,
    port                     => $port,
    protocol                 => 2,
    # the container has a TTY, on which Net::SSH::Perl would otherwise ask
    interactive              => 0,
    strict_host_key_checking => $strict,
    user_known_hosts         => $file,
    global_known_hosts       => '/dev/null',
);
$ssh->login($user, $password);
# until the server closes the channel
my ($out, $err, $exit) = $ssh->cmd($command);
print $out if defined $out;
print STDERR $err if defined $err;
# Net::SSH::Perl has no explicit disconnect; the connection is closed when the object goes away
undef $ssh;
