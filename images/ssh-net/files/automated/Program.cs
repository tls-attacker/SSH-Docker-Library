// Connects, authenticates with a password, runs one command in an exec channel, prints its output and disconnects.
//
// Usage: SshNetClient host port user password [command]
//
// Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it, keys
// are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for this
// connection only (once) or rejected (no). A key that differs from a known one of the same type for the host is
// always rejected. SSH.NET has no known_hosts support of its own, so this follows OpenSSH's rules for
// plain (unhashed) entries.
using Renci.SshNet;
using Renci.SshNet.Common;

if (args.Length < 4)
{
    Console.Error.WriteLine("Usage: SshNetClient host port user password [command]");
    return 2;
}
var host = args[0];
var port = int.Parse(args[1]);
var user = args[2];
var password = args[3];
var command = args.Length > 4 ? args[4] : "pwd";

var prompt = Environment.GetEnvironmentVariable("ACCEPT_HOSTKEY");
if (prompt != null && prompt is not ("yes" or "once" or "no"))
{
    Console.Error.WriteLine($"ACCEPT_HOSTKEY={prompt} is not supported by SSH.NET");
    return 1;
}

// As SSH.NET's documented examples (docfx/examples.md, 2026.0.1: "Verify host identify", "Run a command"): a client
// with a password, a HostKeyReceived handler, RunCommand, Disconnect
using var client = new SshClient(host, port, user, password);
client.ConnectionInfo.Timeout = TimeSpan.FromSeconds(10);
client.HostKeyReceived += (_, e) => e.CanTrust = prompt == null || KnownHosts.Decide(host, port, e, prompt);

Console.WriteLine($"Trying to connect to: [host={host}, port={port}, username={user}]");
try
{
    client.Connect();
    // until the server closes the channel
    using (var sshCommand = client.RunCommand(command))
    {
        Console.Write(sshCommand.Result);
        Console.Error.Write(sshCommand.Error);
    }
    client.Disconnect();
}
catch (Exception e) when (e is SshException or System.Net.Sockets.SocketException or TimeoutException)
{
    // an unhandled exception would abort the runtime with a crash dump
    Console.Error.WriteLine(e);
    return 1;
}
return 0;

static class KnownHosts
{
    private static readonly string Path = System.IO.Path.Combine(
        Environment.GetFolderPath(Environment.SpecialFolder.UserProfile), ".ssh", "known_hosts");

    /// <summary>Whether to trust the key: known keys yes, changed keys no, unknown keys as the prompt says.</summary>
    public static bool Decide(string host, int port, HostKeyEventArgs e, string prompt)
    {
        var pattern = port == 22 ? host : $"[{host}]:{port}";
        var key = Convert.ToBase64String(e.HostKey);
        var sameType = Entries()
            .Where(entry => entry.Patterns.Contains(pattern) && entry.Type == e.HostKeyName)
            .ToList();
        if (sameType.Any(entry => entry.Key == key))
        {
            return true;
        }
        if (sameType.Count > 0)
        {
            Console.Error.WriteLine($"The {e.HostKeyName} host key of {pattern} has changed, rejecting it");
            return false;
        }
        switch (prompt)
        {
            case "yes":
                Directory.CreateDirectory(System.IO.Path.GetDirectoryName(Path)!);
                File.AppendAllText(Path, $"{pattern} {e.HostKeyName} {key}\n");
                return true;
            case "once":
                return true;
            default:
                Console.Error.WriteLine($"Rejecting the host key of {pattern} (ACCEPT_HOSTKEY=no)");
                return false;
        }
    }

    private static IEnumerable<(string[] Patterns, string Type, string Key)> Entries()
    {
        if (!File.Exists(Path))
        {
            yield break;
        }
        foreach (var line in File.ReadLines(Path))
        {
            var fields = line.Split(' ', StringSplitOptions.RemoveEmptyEntries);
            if (fields.Length < 3 || fields[0].StartsWith('#'))
            {
                continue;
            }
            yield return (fields[0].Split(','), fields[1], fields[2]);
        }
    }
}
