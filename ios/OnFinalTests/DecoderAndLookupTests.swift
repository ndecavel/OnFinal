import XCTest
@testable import OnFinal

final class AbbreviationDecoderTests: XCTestCase {
    // A fixed in-memory table mirrors a slice of abbreviations.json (§5).
    private let decoder = AbbreviationDecoder(table: [
        "MIRL": .init(category: "lighting",
                      expansion: "Medium Intensity Runway Lights"),
        "ASPH": .init(category: "surface", expansion: "Asphalt"),
        "MALSR": .init(category: "approach_lighting",
                       expansion: "Medium Intensity Approach Lighting System "
                                  + "with Runway Alignment Indicator Lights"),
    ])

    func testDecodeReturnsExpansion() {
        XCTAssertEqual(decoder.decode("MIRL"), "Medium Intensity Runway Lights")
        XCTAssertEqual(decoder.decode("ASPH"), "Asphalt")
    }

    func testDecodeIsCaseInsensitive() {
        XCTAssertEqual(decoder.decode(" mirl "), "Medium Intensity Runway Lights")
    }

    func testUnknownCodeFallsBackToRaw() {
        XCTAssertEqual(decoder.decode("ZZZZ"), "ZZZZ")
        XCTAssertEqual(decoder.decode(nil), "")
    }

    func testCategoryDisambiguation() {
        XCTAssertEqual(decoder.decode("ASPH", category: "surface"), "Asphalt")
        // Surface code under the lighting table → raw fallback.
        XCTAssertEqual(decoder.decode("ASPH", category: "lighting"), "ASPH")
        XCTAssertFalse(decoder.hasExpansion("ASPH", category: "lighting"))
        XCTAssertTrue(decoder.hasExpansion("MIRL", category: "lighting"))
    }
}

/// Exercises `resolveIdentifier` against the bundled database (§6). Requires
/// airports.sqlite in the test bundle's resources.
final class IdentifierResolutionTests: XCTestCase {
    private func makeRepository() throws -> AirportRepository {
        let db = try AirportDatabase(bundle: Bundle(for: Self.self))
        return AirportRepository(db: db)
    }

    func testResolvesFAAId() throws {
        guard case .found(let b) = try makeRepository().resolveIdentifier("CXP")
        else { return XCTFail("CXP should resolve") }
        XCTAssertEqual(b.airport.faaId, "CXP")
        XCTAssertEqual(b.airport.elevationFt.map { Int($0.rounded()) }, 4704)
    }

    func testResolvesICAOByStrippingLeadingK() throws {
        guard case .found(let b) = try makeRepository().resolveIdentifier("kcxp")
        else { return XCTFail("KCXP should resolve") }
        XCTAssertEqual(b.airport.icaoId, "KCXP")
        XCTAssertEqual(b.runways.first?.rwyId, "09/27")
    }

    func testUnknownGarbageIsNotFound() throws {
        guard case .notFound = try makeRepository().resolveIdentifier("12")
        else { return XCTFail("expected notFound") }
    }

    func testValidButAbsentICAOIsOutOfRegion() throws {
        // Well-formed US ICAO we don't carry → best-effort out-of-region hint.
        guard case .outOfRegion = try makeRepository().resolveIdentifier("KJFK")
        else { return XCTFail("expected outOfRegion") }
    }
}
