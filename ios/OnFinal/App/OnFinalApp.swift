import SwiftUI

@main
struct OnFinalApp: App {
    // Built once at launch; the DB and decoder are read-only and offline.
    @StateObject private var model = AppModel()

    var body: some Scene {
        WindowGroup {
            ContentView()
                .environmentObject(model)
                .environment(\.decoder, model.decoder)
        }
    }
}

/// Owns the offline data layer and current lookup state.
final class AppModel: ObservableObject {
    let decoder: AbbreviationDecoder
    private let repository: AirportRepository?

    @Published var query: String = ""
    @Published var result: LookupResult?
    /// Set when the bundled database could not be opened at launch.
    @Published var loadError: String?

    init() {
        decoder = AbbreviationDecoder()
        do {
            repository = try AirportRepository()
        } catch {
            repository = nil
            loadError = String(describing: error)
        }
    }

    func search() {
        let raw = query
        guard repository != nil else { return }
        let trimmed = raw.trimmingCharacters(in: .whitespacesAndNewlines)
        guard !trimmed.isEmpty else { result = nil; return }
        result = repository?.resolveIdentifier(trimmed)
    }

    func clear() {
        query = ""
        result = nil
    }
}

// Make the decoder reachable from any view via the environment.
private struct DecoderKey: EnvironmentKey {
    static let defaultValue = AbbreviationDecoder(table: [:])
}
extension EnvironmentValues {
    var decoder: AbbreviationDecoder {
        get { self[DecoderKey.self] }
        set { self[DecoderKey.self] = newValue }
    }
}
