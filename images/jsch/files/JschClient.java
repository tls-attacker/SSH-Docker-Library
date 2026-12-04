import com.jcraft.jsch.ChannelExec;
import com.jcraft.jsch.HostKey;
import com.jcraft.jsch.HostKeyRepository;
import com.jcraft.jsch.JSch;
import com.jcraft.jsch.Session;
import com.jcraft.jsch.UserInfo;
import java.io.InputStream;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.util.Base64;
import java.util.List;

/**
 * JSch's examples/Exec.java (jsch-2.28.8) without its Swing dialogs: connects, authenticates with the password from
 * the command line, runs one command in an exec channel, prints its output until the server closes the channel and
 * disconnects.
 *
 * <p>Usage: JschClient host port user password [command]
 *
 * <p>Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it,
 * keys are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for
 * this connection only (once) or rejected (no). A key that differs from a known one for the host is always rejected.
 */
public class JschClient {

    private static final Path KNOWN_HOSTS = Path.of(System.getProperty("user.home"), ".ssh", "known_hosts");

    public static void main(String[] args) throws Exception {
        if (args.length < 4) {
            System.err.println("Usage: JschClient host port user password [command]");
            System.exit(2);
        }
        String host = args[0];
        int port = Integer.parseInt(args[1]);
        String user = args[2];
        String password = args[3];
        String command = args.length > 4 ? args[4] : "pwd";

        JSch jsch = new JSch();
        Session session;
        String prompt = System.getenv("ACCEPT_HOSTKEY");
        if (prompt == null) {
            session = jsch.getSession(user, host, port);
            session.setConfig("StrictHostKeyChecking", "no");
        } else {
            if (!List.of("yes", "once", "no").contains(prompt)) {
                System.err.println("ACCEPT_HOSTKEY=" + prompt + " is not supported by JSch");
                System.exit(1);
            }
            if (Files.exists(KNOWN_HOSTS)) {
                jsch.setKnownHosts(KNOWN_HOSTS.toString());
            }
            jsch.setHostKeyRepository(new PolicyRepository(jsch.getHostKeyRepository(), prompt));
            session = jsch.getSession(user, host, port);
            // the repository decides on unknown keys, so JSch only has to enforce its answer
            session.setConfig("StrictHostKeyChecking", "yes");
        }
        // the only credential; JSch's default PreferredAuthentications order stays (keyboard-interactive answers a
        // password prompt with it)
        session.setPassword(password);

        System.out.println("Trying to connect to: [host=" + host + ", port=" + port + ", username=" + user + "]");
        session.connect(10_000);
        // from here on as JSch's examples/Exec.java (jsch-2.28.8)
        ChannelExec channel = (ChannelExec) session.openChannel("exec");
        channel.setCommand(command);
        channel.setInputStream(null);
        channel.setErrStream(System.err);
        InputStream in = channel.getInputStream();
        channel.connect(10_000);

        byte[] tmp = new byte[1024];
        while (true) {
            while (in.available() > 0) {
                int i = in.read(tmp, 0, 1024);
                if (i < 0) {
                    break;
                }
                System.out.print(new String(tmp, 0, i));
            }
            if (channel.isClosed()) {
                if (in.available() > 0) {
                    continue;
                }
                System.out.println("exit-status: " + channel.getExitStatus());
                break;
            }
            try {
                Thread.sleep(1000);
            } catch (Exception ee) {
            }
        }
        channel.disconnect();
        session.disconnect();
    }

    /** Treats unknown host keys as ACCEPT_HOSTKEY says, see {@link JschClient}. */
    private static final class PolicyRepository implements HostKeyRepository {
        private final HostKeyRepository known;
        private final String prompt;

        PolicyRepository(HostKeyRepository known, String prompt) {
            this.known = known;
            this.prompt = prompt;
        }

        @Override
        public int check(String host, byte[] key) {
            int result = known.check(host, key);
            if (result != NOT_INCLUDED) {
                return result;
            }
            switch (prompt) {
                case "yes":
                    store(host, key);
                    return OK;
                case "once":
                    return OK;
                default:
                    System.err.println("Rejecting the host key of " + host + " (ACCEPT_HOSTKEY=no)");
                    return NOT_INCLUDED;
            }
        }

        /** Appends the key to known_hosts as OpenSSH would, `[host]:port` for ports other than 22. */
        private void store(String host, byte[] key) {
            try {
                String line = host + " " + new HostKey(host, key).getType() + " "
                        + Base64.getEncoder().encodeToString(key) + "\n";
                Files.createDirectories(KNOWN_HOSTS.getParent());
                Files.writeString(KNOWN_HOSTS, line, StandardCharsets.UTF_8,
                        StandardOpenOption.CREATE, StandardOpenOption.APPEND);
            } catch (Exception e) {
                throw new IllegalStateException("Could not store the host key of " + host, e);
            }
        }

        @Override
        public void add(HostKey hostkey, UserInfo ui) {
            known.add(hostkey, ui);
        }

        @Override
        public void remove(String host, String type) {
            known.remove(host, type);
        }

        @Override
        public void remove(String host, String type, byte[] key) {
            known.remove(host, type, key);
        }

        @Override
        public String getKnownHostsRepositoryID() {
            return known.getKnownHostsRepositoryID();
        }

        @Override
        public HostKey[] getHostKey() {
            return known.getHostKey();
        }

        @Override
        public HostKey[] getHostKey(String host, String type) {
            return known.getHostKey(host, type);
        }
    }
}
