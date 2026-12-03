// swift-tools-version:5.10
import Foundation
import PackageDescription

// the swift-nio-ssh release to build against, from the image's VERSION build argument
let nioSSHVersion = Version(ProcessInfo.processInfo.environment["NIOSSH_VERSION"] ?? "0.15.1")!

let package = Package(
    name: "NIOSSHClient",
    dependencies: [
        .package(url: "https://github.com/apple/swift-nio-ssh.git", exact: nioSSHVersion),
        .package(url: "https://github.com/apple/swift-nio.git", from: "2.65.0"),
    ],
    targets: [
        .executableTarget(
            name: "NIOSSHClient",
            dependencies: [
                .product(name: "NIOSSH", package: "swift-nio-ssh"),
                .product(name: "NIOCore", package: "swift-nio"),
                .product(name: "NIOPosix", package: "swift-nio"),
                // for the example's InteractivePasswordPromptDelegate
                .product(name: "NIOConcurrencyHelpers", package: "swift-nio"),
            ]
        )
    ]
)
