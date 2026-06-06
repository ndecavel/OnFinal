import Foundation

/// Reads the bundled database and assembles briefings. Owns the single lookup
/// entry point `resolveIdentifier` (§6) — the seam the voice layer will reuse.
final class AirportRepository {
    private let db: AirportDatabase

    init(db: AirportDatabase) { self.db = db }

    convenience init() throws { self.init(db: try AirportDatabase()) }

    // MARK: - Lookup (§6)

    /// Normalize → try FAA id, then ICAO id, then K-stripped FAA id.
    /// Returns one of the three states the UI must handle.
    func resolveIdentifier(_ raw: String) -> LookupResult {
        let normalized = raw.trimmingCharacters(in: .whitespacesAndNewlines)
            .uppercased()
        guard !normalized.isEmpty else { return .notFound(query: raw) }

        if let airport = findAirport(normalized) {
            return .found(buildBriefing(for: airport))
        }
        // Common case: user types ICAO "KCXP" but NASR stores FAA id "CXP".
        if normalized.count == 4, normalized.hasPrefix("K") {
            let stripped = String(normalized.dropFirst())
            if let airport = findAirport(stripped) {
                return .found(buildBriefing(for: airport))
            }
        }

        // Best-effort out-of-region hint (§6, optional): a syntactically valid
        // US ICAO that we simply don't carry is most likely outside the
        // Western-US v1 scope rather than a typo.
        if isPlausibleUSICAO(normalized) {
            return .outOfRegion(query: raw.trimmingCharacters(in: .whitespaces))
        }
        return .notFound(query: raw.trimmingCharacters(in: .whitespaces))
    }

    private func isPlausibleUSICAO(_ id: String) -> Bool {
        guard id.count == 4, id.hasPrefix("K") else { return false }
        return id.allSatisfy { $0.isLetter }
    }

    private func findAirport(_ id: String) -> Airport? {
        let sql = """
            SELECT site_no, icao_id, faa_id, name, state_code, city,
                   elevation_ft, latitude, longitude, ownership, facility_use
            FROM airport WHERE faa_id = ? OR icao_id = ? LIMIT 1
            """
        return (try? db.query(sql, [id, id], decode: Self.decodeAirport))?.first
    }

    // MARK: - Briefing assembly (§7)

    private func buildBriefing(for airport: Airport) -> Briefing {
        Briefing(
            airport: airport,
            frequencies: frequencies(for: airport.siteNo),
            runways: runways(for: airport.siteNo),
            currency: dataCurrency())
    }

    private func frequencies(for siteNo: String) -> [Frequency] {
        let sql = """
            SELECT id, type, value_mhz, label FROM frequency
            WHERE site_no = ? ORDER BY id
            """
        let rows = (try? db.query(sql, [siteNo]) { r in
            Frequency(id: r.int(0) ?? 0, type: r.text(1) ?? "",
                      valueMhz: r.text(2) ?? "", label: r.text(3))
        }) ?? []
        return rows.sorted { Self.freqRank($0.type) < Self.freqRank($1.type) }
    }

    private func runways(for siteNo: String) -> [Runway] {
        let rwySQL = """
            SELECT id, rwy_id, length_ft, width_ft, surface FROM runway
            WHERE site_no = ? ORDER BY length_ft DESC, rwy_id
            """
        let bases = (try? db.query(rwySQL, [siteNo]) { r in
            (id: r.int(0) ?? 0, rwyId: r.text(1) ?? "",
             len: r.int(2), wid: r.int(3), surf: r.text(4))
        }) ?? []

        return bases.map { b in
            let endSQL = """
                SELECT id, end_id, markings, app_lighting, edge_lighting
                FROM runway_end WHERE runway_id = ? ORDER BY end_id
                """
            let ends = (try? db.query(endSQL, [String(b.id)]) { r in
                RunwayEnd(id: r.int(0) ?? 0, endId: r.text(1) ?? "",
                          markings: r.text(2), appLighting: r.text(3),
                          edgeLighting: r.text(4))
            }) ?? []
            return Runway(id: b.id, rwyId: b.rwyId, lengthFt: b.len,
                          widthFt: b.wid, surface: b.surf, ends: ends)
        }
    }

    private func dataCurrency() -> DataCurrency {
        let rows = (try? db.query(
            "SELECT nasr_cycle_effective, built_at, states FROM meta LIMIT 1") { r in
            DataCurrency(nasrCycleEffective: r.text(0), builtAt: r.text(1),
                         states: r.text(2))
        }) ?? []
        return rows.first ?? DataCurrency(nasrCycleEffective: nil,
                                          builtAt: nil, states: nil)
    }

    // MARK: - Helpers

    private static func decodeAirport(_ r: Row) -> Airport {
        Airport(siteNo: r.text(0) ?? "", icaoId: r.text(1),
                faaId: r.text(2) ?? "", name: r.text(3) ?? "",
                stateCode: r.text(4) ?? "", city: r.text(5),
                elevationFt: r.double(6), latitude: r.double(7),
                longitude: r.double(8), ownership: r.text(9),
                facilityUse: r.text(10))
    }

    /// CTAF/UNICOM and tower most prominent (§7).
    private static func freqRank(_ type: String) -> Int {
        switch type {
        case "CTAF": return 0
        case "TOWER": return 1
        case "UNICOM": return 2
        case "ATIS": return 3
        case "AWOS": return 4
        case "ASOS": return 5
        default: return 6
        }
    }
}
