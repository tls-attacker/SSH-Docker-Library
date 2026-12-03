// swift-nio-ssh's NIOSSHClient example (Sources/NIOSSHClient, tag 0.15.3) for a client without a terminal: connects,
// authenticates with the example's InteractivePasswordPromptDelegate (copied unchanged; it never prompts, as user and
// password are given), runs one command in an exec channel and prints its output until the server closes the channel.
// Changed from the example: positional arguments instead of SimpleCLIParser, a known_hosts host key delegate instead
// of AcceptAllHostKeysDelegate, and the output written directly instead of through a stdin/stdout pipe channel.
//
// Usage: NIOSSHClient host port user password [command]
//
// Host keys: without ACCEPT_HOSTKEY every key is accepted, as before host key handling was configurable. With it, keys
// are checked against ~/.ssh/known_hosts, and a key that is not there is accepted and stored (yes), accepted for this
// connection only (once) or rejected (no). A key that differs from a known one of the same type for the host is
// always rejected. swift-nio-ssh has no known_hosts support of its own, so this follows OpenSSH's
// rules for plain (unhashed) entries.
import Foundation
import NIOCore
import NIOPosix
import NIOSSH

struct ClientError: Error, CustomStringConvertible {
    let description: String
}

// As in the example's ExecHandler.swift
enum SSHClientError: Swift.Error {
    case passwordAuthenticationNotSupported
    case commandExecFailed
    case invalidChannelType
    case invalidData
}

/// Decides on the server's host key as ACCEPT_HOSTKEY says, see the top of this file.
final class HostKeyDelegate: NIOSSHClientServerAuthenticationDelegate {
    private static let knownHosts = FileManager.default.homeDirectoryForCurrentUser
        .appendingPathComponent(".ssh/known_hosts")

    private let pattern: String
    private let prompt: String?

    init(host: String, port: Int, prompt: String?) {
        self.pattern = port == 22 ? host : "[\(host)]:\(port)"
        self.prompt = prompt
    }

    func validateHostKey(hostKey: NIOSSHPublicKey, validationCompletePromise: EventLoopPromise<Void>) {
        do {
            try decide(hostKey)
            validationCompletePromise.succeed(())
        } catch {
            FileHandle.standardError.write("\(error)\n".data(using: .utf8)!)
            validationCompletePromise.fail(error)
        }
    }

    private func decide(_ hostKey: NIOSSHPublicKey) throws {
        guard let prompt else { return }
        // "<type> <base64>"
        let fields = String(openSSHPublicKey: hostKey).split(separator: " ").map(String.init)
        let (type, key) = (fields[0], fields[1])
        let sameType = entries().filter { $0.patterns.contains(pattern) && $0.type == type }
        if sameType.contains(where: { $0.key == key }) {
            return
        }
        if !sameType.isEmpty {
            throw ClientError(description: "The \(type) host key of \(pattern) has changed, rejecting it")
        }
        switch prompt {
        case "yes":
            let url = Self.knownHosts
            try FileManager.default.createDirectory(
                at: url.deletingLastPathComponent(), withIntermediateDirectories: true)
            if !FileManager.default.fileExists(atPath: url.path) {
                FileManager.default.createFile(atPath: url.path, contents: nil)
            }
            let handle = try FileHandle(forWritingTo: url)
            defer { try? handle.close() }
            try handle.seekToEnd()
            try handle.write(contentsOf: "\(pattern) \(type) \(key)\n".data(using: .utf8)!)
        case "once":
            return
        default:
            throw ClientError(description: "Rejecting the host key of \(pattern) (ACCEPT_HOSTKEY=no)")
        }
    }

    private func entries() -> [(patterns: [String], type: String, key: String)] {
        guard let content = try? String(contentsOf: Self.knownHosts, encoding: .utf8) else { return [] }
        return content.split(separator: "\n").compactMap { line in
            let fields = line.split(separator: " ", omittingEmptySubsequences: true).map(String.init)
            guard fields.count >= 3, !fields[0].hasPrefix("#") else { return nil }
            return (fields[0].split(separator: ",").map(String.init), fields[1], fields[2])
        }
    }
}

/// The example's ExampleExecHandler without its pipe channel: sends the exec request (want-reply false, as the
/// example) once the channel is open and prints what comes back. The channel stays half-closed after the server's
/// EOF until the server closes it, as in the example.
final class ExecHandler: ChannelDuplexHandler {
    typealias InboundIn = SSHChannelData
    typealias InboundOut = ByteBuffer
    typealias OutboundIn = ByteBuffer
    typealias OutboundOut = SSHChannelData

    private let command: String

    init(command: String) {
        self.command = command
    }

    func handlerAdded(context: ChannelHandlerContext) {
        context.channel.setOption(ChannelOptions.allowRemoteHalfClosure, value: true).whenFailure { error in
            context.fireErrorCaught(error)
        }
    }

    func channelActive(context: ChannelHandlerContext) {
        let execRequest = SSHChannelRequestEvent.ExecRequest(command: command, wantReply: false)
        context.triggerUserOutboundEvent(execRequest).whenFailure { _ in
            context.close(promise: nil)
        }
    }

    func userInboundEventTriggered(context: ChannelHandlerContext, event: Any) {
        switch event {
        case is SSHChannelRequestEvent.ExitStatus:
            break
        default:
            context.fireUserInboundEventTriggered(event)
        }
    }

    func channelRead(context: ChannelHandlerContext, data: NIOAny) {
        let data = unwrapInboundIn(data)
        // as the example: anything but data on the channel or stderr ends the client
        guard case .byteBuffer(let bytes) = data.data else {
            fatalError("Unexpected read type")
        }
        let output = Data(bytes.readableBytesView)
        switch data.type {
        case .channel:
            FileHandle.standardOutput.write(output)
        case .stdErr:
            FileHandle.standardError.write(output)
        default:
            fatalError("Unexpected message type")
        }
    }
}

/// Closes the channel on any error, which ends the run.
final class ErrorHandler: ChannelInboundHandler {
    typealias InboundIn = Any

    func errorCaught(context: ChannelHandlerContext, error: Error) {
        FileHandle.standardError.write("Error in pipeline: \(error)\n".data(using: .utf8)!)
        context.close(promise: nil)
    }
}

let arguments = CommandLine.arguments
guard arguments.count >= 5, let port = Int(arguments[2]) else {
    FileHandle.standardError.write("Usage: NIOSSHClient host port user password [command]\n".data(using: .utf8)!)
    exit(2)
}
let (host, user, password) = (arguments[1], arguments[3], arguments[4])
let command = arguments.count > 5 ? arguments[5] : "pwd"
let prompt = ProcessInfo.processInfo.environment["ACCEPT_HOSTKEY"]
if let prompt, !["yes", "once", "no"].contains(prompt) {
    FileHandle.standardError.write("ACCEPT_HOSTKEY=\(prompt) is not supported by SwiftNIO SSH\n".data(using: .utf8)!)
    exit(1)
}

let group = MultiThreadedEventLoopGroup(numberOfThreads: 1)
defer { try? group.syncShutdownGracefully() }

let bootstrap = ClientBootstrap(group: group)
    .channelInitializer { channel in
        channel.eventLoop.makeCompletedFuture {
            try channel.pipeline.syncOperations.addHandlers([
                NIOSSHHandler(
                    role: .client(
                        .init(
                            userAuthDelegate: InteractivePasswordPromptDelegate(username: user, password: password),
                            serverAuthDelegate: HostKeyDelegate(host: host, port: port, prompt: prompt))),
                    allocator: channel.allocator,
                    inboundChildChannelInitializer: nil),
                ErrorHandler(),
            ])
        }
    }
    .channelOption(ChannelOptions.socket(SocketOptionLevel(SOL_SOCKET), SO_REUSEADDR), value: 1)
    .channelOption(ChannelOptions.socket(SocketOptionLevel(IPPROTO_TCP), TCP_NODELAY), value: 1)

// unbuffered, like the channel output, so the lines keep their order
FileHandle.standardOutput.write("Trying to connect to: [host=\(host), port=\(port), username=\(user)]\n".data(using: .utf8)!)
do {
    let channel = try bootstrap.connect(host: host, port: port).wait()
    let childChannel: Channel = try channel.pipeline.handler(type: NIOSSHHandler.self).flatMap { sshHandler in
        let promise = channel.eventLoop.makePromise(of: Channel.self)
        sshHandler.createChannel(promise) { childChannel, channelType in
            guard channelType == .session else {
                return channel.eventLoop.makeFailedFuture(SSHClientError.invalidChannelType)
            }
            return childChannel.eventLoop.makeCompletedFuture {
                try childChannel.pipeline.syncOperations.addHandlers([ExecHandler(command: command), ErrorHandler()])
            }
        }
        return promise.futureResult
    }.wait()
    // until the channel is closed
    try childChannel.closeFuture.wait()
    try channel.close().wait()
} catch {
    FileHandle.standardError.write("\(error)\n".data(using: .utf8)!)
    exit(1)
}
