import Foundation

/// Decodes raw FAA/NASR abbreviations into plain English using the bundled
/// abbreviations.json (§5). The view uses this for *all* code→text rendering;
/// expansions are never hardcoded in a view.
final class AbbreviationDecoder {
    struct Entry: Decodable, Equatable {
        let category: String
        let expansion: String
    }

    private let table: [String: Entry]

    init(table: [String: Entry]) { self.table = table }

    /// Loads abbreviations.json from the bundle. Falls back to an empty table
    /// (decode then returns raw codes unchanged) so a missing file never crashes.
    convenience init(resource: String = "abbreviations",
                     bundle: Bundle = .main) {
        guard let url = bundle.url(forResource: resource, withExtension: "json"),
              let data = try? Data(contentsOf: url),
              let table = try? JSONDecoder().decode([String: Entry].self, from: data)
        else {
            self.init(table: [:])
            return
        }
        self.init(table: table)
    }

    /// Returns the plain-English expansion, or the raw code if unknown. When a
    /// `category` is given it must also match (lighting vs. surface collide).
    func decode(_ code: String?, category: String? = nil) -> String {
        guard let code, !code.isEmpty else { return "" }
        let key = code.trimmingCharacters(in: .whitespaces).uppercased()
        guard let entry = table[key],
              category == nil || entry.category == category else {
            return code
        }
        return entry.expansion
    }

    /// True when a tappable expansion exists for this code+category.
    func hasExpansion(_ code: String?, category: String? = nil) -> Bool {
        guard let code, !code.isEmpty else { return false }
        let key = code.trimmingCharacters(in: .whitespaces).uppercased()
        guard let entry = table[key] else { return false }
        return category == nil || entry.category == category
    }
}
