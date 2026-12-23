// swift-tools-version:5.9
// dokan-toolkit Swift port (STAGED, not yet verified: see README.md).
// No dependencies: the Dokan library uses Foundation only, so it can be
// added to an iOS/macOS app as a local package. DokanExample is a small
// command-line demo; DokanTests is the conformance suite (XCTest) that
// reads ../../conformance/fixtures.json.
import PackageDescription

let package = Package(
    name: "Dokan",
    products: [
        .library(name: "Dokan", targets: ["Dokan"]),
        .executable(name: "DokanExample", targets: ["DokanExample"]),
    ],
    dependencies: [],
    targets: [
        .target(name: "Dokan"),
        .executableTarget(name: "DokanExample", dependencies: ["Dokan"]),
        .testTarget(name: "DokanTests", dependencies: ["Dokan"]),
    ]
)
