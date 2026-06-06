import Foundation
import SQLite3

// Minimal read-only SQLite wrapper over the bundled airports.sqlite.
// Uses the system SQLite3 C API directly so the app has zero external
// dependencies (GRDB is a fine drop-in alternative — see ios/README.md).

private let SQLITE_TRANSIENT = unsafeBitCast(-1, to: sqlite3_destructor_type.self)

enum DatabaseError: Error, CustomStringConvertible {
    case resourceMissing
    case openFailed(String)
    case prepareFailed(String)

    var description: String {
        switch self {
        case .resourceMissing: return "airports.sqlite not found in bundle"
        case .openFailed(let m): return "open failed: \(m)"
        case .prepareFailed(let m): return "prepare failed: \(m)"
        }
    }
}

/// One row exposed as a small column accessor passed to caller closures.
struct Row {
    fileprivate let stmt: OpaquePointer

    func text(_ i: Int32) -> String? {
        guard sqlite3_column_type(stmt, i) != SQLITE_NULL,
              let c = sqlite3_column_text(stmt, i) else { return nil }
        return String(cString: c)
    }
    func int(_ i: Int32) -> Int? {
        sqlite3_column_type(stmt, i) == SQLITE_NULL
            ? nil : Int(sqlite3_column_int64(stmt, i))
    }
    func double(_ i: Int32) -> Double? {
        sqlite3_column_type(stmt, i) == SQLITE_NULL
            ? nil : sqlite3_column_double(stmt, i)
    }
}

final class AirportDatabase {
    private let db: OpaquePointer

    /// Opens the bundled database read-only.
    init(resource: String = "airports", ext: String = "sqlite",
         bundle: Bundle = .main) throws {
        guard let url = bundle.url(forResource: resource, withExtension: ext) else {
            throw DatabaseError.resourceMissing
        }
        var handle: OpaquePointer?
        let flags = SQLITE_OPEN_READONLY
        guard sqlite3_open_v2(url.path, &handle, flags, nil) == SQLITE_OK,
              let opened = handle else {
            let msg = handle.map { String(cString: sqlite3_errmsg($0)) } ?? "?"
            sqlite3_close(handle)
            throw DatabaseError.openFailed(msg)
        }
        db = opened
    }

    deinit { sqlite3_close(db) }

    /// Runs a parameterized query, mapping each row via `decode`.
    func query<T>(_ sql: String, _ params: [String] = [],
                  decode: (Row) -> T) throws -> [T] {
        var stmt: OpaquePointer?
        guard sqlite3_prepare_v2(db, sql, -1, &stmt, nil) == SQLITE_OK,
              let prepared = stmt else {
            throw DatabaseError.prepareFailed(String(cString: sqlite3_errmsg(db)))
        }
        defer { sqlite3_finalize(prepared) }
        for (i, p) in params.enumerated() {
            sqlite3_bind_text(prepared, Int32(i + 1), p, -1, SQLITE_TRANSIENT)
        }
        var out: [T] = []
        while sqlite3_step(prepared) == SQLITE_ROW {
            out.append(decode(Row(stmt: prepared)))
        }
        return out
    }
}
