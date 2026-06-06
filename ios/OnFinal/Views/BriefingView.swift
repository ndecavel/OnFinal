import SwiftUI

/// The single scrollable briefing card (§7): header, frequencies, runways,
/// data-currency footer.
struct BriefingView: View {
    let briefing: Briefing

    var body: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 20) {
                HeaderSection(airport: briefing.airport)
                Divider()
                FrequenciesSection(frequencies: briefing.frequencies)
                Divider()
                RunwaysSection(runways: briefing.runways)
                CurrencyFooter(currency: briefing.currency)
            }
            .padding(24)
            .frame(maxWidth: 720, alignment: .leading)
            .frame(maxWidth: .infinity)
        }
    }
}

private struct HeaderSection: View {
    let airport: Airport
    @Environment(\.decoder) private var decoder

    var body: some View {
        VStack(alignment: .leading, spacing: 6) {
            HStack(alignment: .firstTextBaseline, spacing: 12) {
                Text(airport.faaId)
                    .font(.system(.largeTitle, design: .rounded).weight(.bold))
                if let icao = airport.icaoId, icao != airport.faaId {
                    Text(icao)
                        .font(.title3.monospaced())
                        .foregroundStyle(.secondary)
                }
            }
            Text(airport.name.capitalized)
                .font(.title2.weight(.semibold))
            Text(locationLine)
                .font(.body)
                .foregroundStyle(.secondary)
            if let elev = airport.elevationFt {
                Label("Field elevation \(Int(elev.rounded())) ft MSL",
                      systemImage: "mountain.2")
                    .font(.callout)
                    .padding(.top, 2)
            }
        }
    }

    private var locationLine: String {
        [airport.city?.capitalized, airport.stateCode]
            .compactMap { $0 }
            .joined(separator: ", ")
    }
}

private struct FrequenciesSection: View {
    let frequencies: [Frequency]

    var body: some View {
        VStack(alignment: .leading, spacing: 10) {
            SectionTitle("Frequencies")
            if frequencies.isEmpty {
                Text("No published frequencies.")
                    .font(.callout).foregroundStyle(.secondary)
            } else {
                ForEach(frequencies) { freq in
                    HStack(alignment: .firstTextBaseline) {
                        DecodedCode(code: freq.type, category: "frequency")
                        if let label = freq.label,
                           label.uppercased() != freq.type.uppercased() {
                            Text(label).font(.callout).foregroundStyle(.secondary)
                        }
                        Spacer()
                        Text(freq.valueMhz)
                            .font(.title3.monospaced().weight(.semibold))
                    }
                }
            }
        }
    }
}

private struct RunwaysSection: View {
    let runways: [Runway]

    var body: some View {
        VStack(alignment: .leading, spacing: 14) {
            SectionTitle("Runways")
            if runways.isEmpty {
                Text("No runway data.")
                    .font(.callout).foregroundStyle(.secondary)
            } else {
                ForEach(runways) { RunwayCard(runway: $0) }
            }
        }
    }
}

private struct RunwayCard: View {
    let runway: Runway

    var body: some View {
        VStack(alignment: .leading, spacing: 8) {
            HStack(alignment: .firstTextBaseline) {
                Text(runway.rwyId)
                    .font(.title3.monospaced().weight(.bold))
                Spacer()
                if let dims {
                    Text(dims).font(.callout).foregroundStyle(.secondary)
                }
            }
            LabeledCode(label: "Surface", code: runway.surface,
                        category: "surface")
            ForEach(runway.ends) { end in
                VStack(alignment: .leading, spacing: 4) {
                    Text("End \(end.endId)")
                        .font(.callout.weight(.semibold))
                    LabeledCode(label: "Markings", code: end.markings,
                                category: "marking")
                    LabeledCode(label: "Edge lighting", code: end.edgeLighting,
                                category: "lighting")
                    LabeledCode(label: "Approach lighting", code: end.appLighting,
                                category: "approach_lighting")
                }
                .padding(.leading, 12)
            }
        }
        .padding(14)
        .frame(maxWidth: .infinity, alignment: .leading)
        .background(Color(.secondarySystemBackground),
                    in: RoundedRectangle(cornerRadius: 12))
    }

    private var dims: String? {
        guard let l = runway.lengthFt, let w = runway.widthFt else { return nil }
        return "\(l) × \(w) ft"
    }
}

private struct CurrencyFooter: View {
    let currency: DataCurrency

    var body: some View {
        VStack(alignment: .leading, spacing: 4) {
            if let eff = currency.nasrCycleEffective {
                Text("NASR cycle effective \(eff)")
            }
            Text("Educational use only — not an approved EFB. "
                 + "Not for operational navigation.")
        }
        .font(.caption)
        .foregroundStyle(.secondary)
        .padding(.top, 8)
    }
}

private struct SectionTitle: View {
    let text: String
    init(_ text: String) { self.text = text }
    var body: some View {
        Text(text.uppercased())
            .font(.subheadline.weight(.bold))
            .foregroundStyle(.secondary)
            .tracking(0.5)
    }
}
