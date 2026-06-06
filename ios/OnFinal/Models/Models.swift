import Foundation

// Plain value types mirroring the read-only SQLite schema (PROJECT.md §4).
// Decoding of raw NASR codes is never done here — it happens in the view via
// AbbreviationDecoder so expansions are never hardcoded (§7).

struct Airport: Identifiable, Equatable {
    let siteNo: String          // NASR SITE_NO — internal join key & id
    let icaoId: String?         // e.g. "KCXP" (may be nil for small fields)
    let faaId: String           // e.g. "CXP"
    let name: String
    let stateCode: String
    let city: String?
    let elevationFt: Double?
    let latitude: Double?
    let longitude: Double?
    let ownership: String?      // raw NASR code; decode in UI
    let facilityUse: String?    // raw NASR code; decode in UI

    var id: String { siteNo }
}

struct RunwayEnd: Identifiable, Equatable {
    let id: Int
    let endId: String           // e.g. "09"
    let markings: String?       // raw code
    let appLighting: String?    // approach lighting system, e.g. "MALSR"
    let edgeLighting: String?   // e.g. "MIRL", "HIRL", "PCL"
}

struct Runway: Identifiable, Equatable {
    let id: Int
    let rwyId: String           // e.g. "09/27"
    let lengthFt: Int?
    let widthFt: Int?
    let surface: String?        // raw NASR code; decode via abbreviations
    let ends: [RunwayEnd]
}

struct Frequency: Identifiable, Equatable {
    let id: Int
    let type: String            // "CTAF","TOWER","ATIS","ASOS","AWOS",...
    let valueMhz: String        // TEXT to preserve trailing zeros (122.80)
    let label: String?
}

struct DataCurrency: Equatable {
    let nasrCycleEffective: String?
    let builtAt: String?
    let states: String?
}

/// Everything the briefing card needs, assembled by the repository.
struct Briefing: Equatable {
    let airport: Airport
    let frequencies: [Frequency]
    let runways: [Runway]
    let currency: DataCurrency
}

/// The three result states the UI must handle (§6). `resolveIdentifier` is the
/// single seam the future voice layer plugs into (§8).
enum LookupResult: Equatable {
    case found(Briefing)
    case notFound(query: String)
    case outOfRegion(query: String)
}
