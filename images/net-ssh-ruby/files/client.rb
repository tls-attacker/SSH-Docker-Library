# The synopsis of Net::SSH's README (net-ssh v8.2.0): Net::SSH.start with a password, exec! one command, print its
# output; the end of the block closes the connection. Authentication methods and algorithms stay Net::SSH's defaults.
#
# Usage: client.rb host port user password [command]
#
# Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it, keys
# are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for this
# connection only (once) or rejected (no). A key that differs from a known one for the host is always rejected.
require 'fileutils'
require 'net/ssh'
require 'tmpdir'

if ARGV.length < 4
  warn 'Usage: client.rb host port user password [command]'
  exit 2
end
host, port, user, password = ARGV[0], ARGV[1].to_i, ARGV[2], ARGV[3]
command = ARGV[4] || 'pwd'

KNOWN_HOSTS = File.expand_path('~/.ssh/known_hosts')

def host_key_options(prompt)
  case prompt
  when nil
    { verify_host_key: :never }
  when 'yes'
    FileUtils.mkdir_p(File.dirname(KNOWN_HOSTS))
    { verify_host_key: :accept_new, user_known_hosts_file: KNOWN_HOSTS }
  when 'once'
    # :accept_new stores every key it accepts, so a copy takes the key that is trusted only this once
    copy = File.join(Dir.mktmpdir, 'known_hosts')
    FileUtils.cp(KNOWN_HOSTS, copy) if File.exist?(KNOWN_HOSTS)
    { verify_host_key: :accept_new, user_known_hosts_file: copy }
  when 'no'
    { verify_host_key: :always, user_known_hosts_file: KNOWN_HOSTS }
  else
    warn "ACCEPT_HOSTKEY=#{prompt} is not supported by Net::SSH"
    exit 1
  end
end

options = {
  port: port,
  password: password,
  # the container has a TTY, on which Net::SSH would otherwise ask for another password after a failed attempt
  non_interactive: true,
  timeout: 10,
}.merge(host_key_options(ENV['ACCEPT_HOSTKEY']))

puts "Trying to connect to: [host=#{host}, port=#{port}, username=#{user}]"
Net::SSH.start(host, user, **options) do |ssh|
  # until the server closes the channel; the block's end closes the connection
  output = ssh.exec!(command)
  puts output
end
