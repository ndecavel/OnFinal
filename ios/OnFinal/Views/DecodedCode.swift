import SwiftUI

/// A raw FAA abbreviation shown as a tappable chip that reveals its plain
/// English expansion in a popover (§7). If the code is unknown it renders as
/// plain, non-interactive text. All decoding goes through AbbreviationDecoder.
struct DecodedCode: View {
    let code: String?
    var category: String? = nil

    @Environment(\.decoder) private var decoder
    @State private var showing = false

    var body: some View {
        if let code, !code.isEmpty {
            if decoder.hasExpansion(code, category: category) {
                Button { showing.toggle() } label: {
                    Text(code.uppercased())
                        .font(.callout.monospaced().weight(.semibold))
                        .padding(.horizontal, 8)
                        .padding(.vertical, 3)
                        .background(Color.accentColor.opacity(0.15),
                                    in: RoundedRectangle(cornerRadius: 6))
                        .overlay(
                            RoundedRectangle(cornerRadius: 6)
                                .strokeBorder(Color.accentColor.opacity(0.35)))
                        .foregroundStyle(Color.accentColor)
                }
                .buttonStyle(.plain)
                .accessibilityHint("Shows the expanded meaning")
                .popover(isPresented: $showing) {
                    VStack(alignment: .leading, spacing: 6) {
                        Text(code.uppercased())
                            .font(.headline.monospaced())
                        Text(decoder.decode(code, category: category))
                            .font(.body)
                            .fixedSize(horizontal: false, vertical: true)
                    }
                    .padding()
                    .frame(maxWidth: 320)
                }
            } else {
                Text(code.uppercased())
                    .font(.callout.monospaced())
                    .foregroundStyle(.secondary)
            }
        }
    }
}

/// A small "label: <code chip>" pair used throughout the runway section.
struct LabeledCode: View {
    let label: String
    let code: String?
    var category: String? = nil

    var body: some View {
        if let code, !code.isEmpty {
            HStack(spacing: 6) {
                Text(label).foregroundStyle(.secondary)
                DecodedCode(code: code, category: category)
            }
            .font(.callout)
        }
    }
}
