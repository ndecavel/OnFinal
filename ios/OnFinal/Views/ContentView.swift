import SwiftUI

/// Top-level screen: the single identifier text field (§ input) and the result
/// area, which renders one of the three LookupResult states (§6).
struct ContentView: View {
    @EnvironmentObject private var model: AppModel
    @FocusState private var fieldFocused: Bool

    var body: some View {
        NavigationStack {
            VStack(spacing: 0) {
                searchField
                Divider()
                resultArea
            }
            .navigationTitle("OnFinal")
            .navigationBarTitleDisplayMode(.inline)
        }
        .onAppear { fieldFocused = true }
    }

    private var searchField: some View {
        HStack(spacing: 10) {
            Image(systemName: "airplane.departure")
                .foregroundStyle(.secondary)
            TextField("Airport identifier (e.g. KCXP or CXP)",
                      text: $model.query)
                .textInputAutocapitalization(.characters)
                .autocorrectionDisabled()
                .submitLabel(.search)
                .focused($fieldFocused)
                .font(.title3.monospaced())
                .onSubmit { model.search() }
            if !model.query.isEmpty {
                Button {
                    model.clear()
                    fieldFocused = true
                } label: {
                    Image(systemName: "xmark.circle.fill")
                        .foregroundStyle(.secondary)
                }
                .buttonStyle(.plain)
            }
        }
        .padding(16)
    }

    @ViewBuilder
    private var resultArea: some View {
        if let error = model.loadError {
            MessageView(systemImage: "exclamationmark.triangle",
                        title: "Data unavailable",
                        message: "The bundled dataset could not be opened.\n\(error)")
        } else {
            switch model.result {
            case .found(let briefing):
                BriefingView(briefing: briefing)
            case .notFound(let query):
                MessageView(systemImage: "magnifyingglass",
                            title: "Not found",
                            message: "No airport matching “\(query)”.")
            case .outOfRegion(let query):
                MessageView(systemImage: "map",
                            title: "Out of region",
                            message: "“\(query)” is not in the Western US "
                                     + "dataset (v1 scope).")
            case nil:
                EmptyPrompt()
            }
        }
    }
}

private struct EmptyPrompt: View {
    var body: some View {
        MessageView(systemImage: "airplane",
                    title: "Offline airport briefing",
                    message: "Type an FAA or ICAO identifier to see "
                             + "frequencies, runways, and lighting.")
    }
}

private struct MessageView: View {
    let systemImage: String
    let title: String
    let message: String

    var body: some View {
        VStack(spacing: 12) {
            Image(systemName: systemImage)
                .font(.system(size: 44))
                .foregroundStyle(.secondary)
            Text(title).font(.title2.weight(.semibold))
            Text(message)
                .font(.body)
                .foregroundStyle(.secondary)
                .multilineTextAlignment(.center)
        }
        .padding(40)
        .frame(maxWidth: .infinity, maxHeight: .infinity)
    }
}
