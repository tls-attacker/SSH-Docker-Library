// ExampleDial of golang.org/x/crypto/ssh (ssh/example_test.go, x/crypto v0.59.0), taking the server, the credentials
// and the command from the command line: dial with a password, run one command in a session, print its output.
// Changed from the example: the HostKeyCallback checks ~/.ssh/known_hosts with the knownhosts package instead of
// FixedHostKey (see hostKeyCallback), the TCP connect is bounded by ClientConfig.Timeout and the key exchange list
// adds diffie-hellman-group-exchange-sha256 (see keyExchanges).
//
// Usage: ssh-client-automated -host host -port port -username user -password password [-command command]
package main

import (
	"bytes"
	"errors"
	"flag"
	"fmt"
	"log"
	"net"
	"os"
	"path/filepath"
	"time"

	"golang.org/x/crypto/ssh"
	"golang.org/x/crypto/ssh/knownhosts"
)

// hostKeyCallback trusts the keys in ~/.ssh/known_hosts and treats unknown keys as ACCEPT_HOSTKEY says: yes (accept
// and append them to known_hosts), once (accept) or no (reject). A key that differs from a known one for the host, a
// revoked key or a broken file is rejected either way, as the knownhosts.KeyError documentation prescribes for
// non-interactive clients. Without ACCEPT_HOSTKEY, host keys are not checked at all, as before.
func hostKeyCallback() (ssh.HostKeyCallback, error) {
	prompt, set := os.LookupEnv("ACCEPT_HOSTKEY")
	if !set {
		return ssh.InsecureIgnoreHostKey(), nil
	}
	if prompt != "yes" && prompt != "once" && prompt != "no" {
		return nil, fmt.Errorf("ACCEPT_HOSTKEY=%s is not supported by gossh", prompt)
	}
	home, err := os.UserHomeDir()
	if err != nil {
		return nil, err
	}
	path := filepath.Join(home, ".ssh", "known_hosts")
	var known ssh.HostKeyCallback
	if _, err := os.Stat(path); err == nil {
		if known, err = knownhosts.New(path); err != nil {
			return nil, err
		}
	}
	return func(hostname string, remote net.Addr, key ssh.PublicKey) error {
		if known != nil {
			err := known(hostname, remote, key)
			var keyErr *knownhosts.KeyError
			// a known key, a changed one (Want lists the known keys) or a broken file
			if err == nil || !errors.As(err, &keyErr) || len(keyErr.Want) > 0 {
				return err
			}
		}
		switch prompt {
		case "no":
			return fmt.Errorf("host key of %s is unknown", hostname)
		case "yes":
			if err := os.MkdirAll(filepath.Dir(path), 0o700); err != nil {
				return err
			}
			file, err := os.OpenFile(path, os.O_APPEND|os.O_CREATE|os.O_WRONLY, 0o644)
			if err != nil {
				return err
			}
			defer file.Close()
			_, err = fmt.Fprintln(file, knownhosts.Line([]string{knownhosts.Normalize(hostname)}, key))
			return err
		}
		return nil
	}, nil
}

// keyExchanges is x/crypto's default key exchange list (defaultKexAlgos in ssh/common.go, v0.59.0, unchanged and in
// its order) followed by diffie-hellman-group-exchange-sha256. x/crypto implements the group exchange and counts it
// as secure (supportedKexAlgos) but does not offer it by default; appending it lets the learner test the DH GEX family
// with this client (--kex pins the method), while every method of the default list keeps its place in the
// negotiation. ssh.SupportedAlgorithms() is not used: it would also add diffie-hellman-group16-sha512 and drop
// diffie-hellman-group14-sha1.
var keyExchanges = []string{
	ssh.KeyExchangeMLKEM768X25519,
	ssh.KeyExchangeCurve25519,
	ssh.KeyExchangeECDHP256,
	ssh.KeyExchangeECDHP384,
	ssh.KeyExchangeECDHP521,
	ssh.KeyExchangeDH14SHA256,
	ssh.InsecureKeyExchangeDH14SHA1,
	ssh.KeyExchangeDHGEXSHA256,
}

func main() {
	host := flag.String("host", "127.0.0.1", "hostname or ip")
	port := flag.Int("port", 22, "port")
	username := flag.String("username", "sshattacker", "username")
	password := flag.String("password", "secret", "password")
	command := flag.String("command", "pwd", "command")
	flag.Parse()

	checkHostKey, err := hostKeyCallback()
	if err != nil {
		log.Fatal("Host key setup failed: ", err)
	}

	// from here on ExampleDial
	config := &ssh.ClientConfig{
		User: *username,
		Auth: []ssh.AuthMethod{
			ssh.Password(*password),
		},
		HostKeyCallback: checkHostKey,
		Timeout:         10 * time.Second,
	}
	config.KeyExchanges = keyExchanges
	addr := net.JoinHostPort(*host, fmt.Sprint(*port))
	fmt.Printf("Trying to connect to: [host=%s, port=%d, username=%s]\n", *host, *port, *username)
	client, err := ssh.Dial("tcp", addr, config)
	if err != nil {
		log.Fatal("Failed to dial: ", err)
	}
	defer client.Close()

	session, err := client.NewSession()
	if err != nil {
		log.Fatal("Failed to create session: ", err)
	}
	defer session.Close()

	var b bytes.Buffer
	session.Stdout = &b
	if err := session.Run(*command); err != nil {
		log.Fatal("Failed to run: " + err.Error())
	}
	fmt.Println(b.String())
}
