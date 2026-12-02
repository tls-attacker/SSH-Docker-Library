import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Duration;
import java.util.EnumSet;
import java.util.List;
import org.apache.sshd.client.SshClient;
import org.apache.sshd.client.channel.ChannelExec;
import org.apache.sshd.client.channel.ClientChannelEvent;
import org.apache.sshd.client.keyverifier.AcceptAllServerKeyVerifier;
import org.apache.sshd.client.keyverifier.KnownHostsServerKeyVerifier;
import org.apache.sshd.client.keyverifier.RejectAllServerKeyVerifier;
import org.apache.sshd.client.keyverifier.ServerKeyVerifier;
import org.apache.sshd.client.session.ClientSession;
import org.apache.sshd.core.CoreModuleProperties;

/**
 * Connects, authenticates with a password, runs one command in an exec channel (as ClientSession.executeRemoteCommand
 * does), prints its output and disconnects.
 *
 * <p>Usage: MinaSshdClient host port user password [command]
 *
 * <p>Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it,
 * keys are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for
 * this connection only (once) or rejected (no). A key that differs from a known one for the host is always rejected,
 * MINA's default for modified keys.
 */
public class MinaSshdClient {

    private static final Path KNOWN_HOSTS = Path.of(System.getProperty("user.home"), ".ssh", "known_hosts");
    private static final Duration TIMEOUT = Duration.ofSeconds(10);

    public static void main(String[] args) throws Exception {
        if (args.length < 4) {
            System.err.println("Usage: MinaSshdClient host port user password [command]");
            System.exit(2);
        }
        String host = args[0];
        int port = Integer.parseInt(args[1]);
        String user = args[2];
        String password = args[3];
        String command = args.length > 4 ? args[4] : "pwd";

        SshClient client = SshClient.setUpDefaultClient();
        client.setServerKeyVerifier(serverKeyVerifier(System.getenv("ACCEPT_HOSTKEY")));
        CoreModuleProperties.PREFERRED_AUTHS.set(client, "password");
        client.start();
        System.out.println("Trying to connect to: [host=" + host + ", port=" + port + ", username=" + user + "]");
        try (ClientSession session = client.connect(user, host, port).verify(TIMEOUT).getSession()) {
            session.addPasswordIdentity(password);
            session.auth().verify(TIMEOUT);
            try (ChannelExec channel = session.createExecChannel(command)) {
                channel.setOut(System.out);
                channel.setErr(System.err);
                channel.open().verify(TIMEOUT);
                // until the server closes the channel
                channel.waitFor(EnumSet.of(ClientChannelEvent.CLOSED), 0L);
                System.out.flush();
            }
        } finally {
            client.stop();
        }
    }

    private static ServerKeyVerifier serverKeyVerifier(String prompt) throws Exception {
        if (prompt == null) {
            return AcceptAllServerKeyVerifier.INSTANCE;
        }
        if (!List.of("yes", "once", "no").contains(prompt)) {
            System.err.println("ACCEPT_HOSTKEY=" + prompt + " is not supported by Apache MINA SSHD");
            System.exit(1);
        }
        Path file = KNOWN_HOSTS;
        if (prompt.equals("once")) {
            // MINA stores every key its delegate accepts, so a copy takes the key that is trusted only this once
            file = Files.createTempFile("known_hosts", "");
            if (Files.exists(KNOWN_HOSTS)) {
                Files.copy(KNOWN_HOSTS, file, StandardCopyOption.REPLACE_EXISTING);
            }
        } else {
            Files.createDirectories(KNOWN_HOSTS.getParent());
        }
        ServerKeyVerifier unknownKeys = prompt.equals("no")
                ? RejectAllServerKeyVerifier.INSTANCE
                : AcceptAllServerKeyVerifier.INSTANCE;
        return new KnownHostsServerKeyVerifier(unknownKeys, file);
    }
}
