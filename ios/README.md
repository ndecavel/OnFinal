# OnFinal — iPadOS app

SwiftUI, iPad-first, fully offline. Reads the bundled read-only
`airports.sqlite` + `abbreviations.json` produced by the Python pipeline.

## Build & run

Requires macOS + Xcode 15+.

```bash
# 1. (Re)generate the data artifacts from the pipeline, then sync them in:
cd ../pipeline && python build_db.py && python build_abbreviations.py && cd ../ios
./copy_artifacts.sh

# 2. Generate the Xcode project and open it:
brew install xcodegen      # one-time
xcodegen generate
open OnFinal.xcodeproj
```

Select an iPad simulator and Run. Type `KCXP` (or `CXP`) to see the Carson
City briefing.

## Layout

```
OnFinal/
  App/OnFinalApp.swift          @main, owns the offline data layer
  Models/Models.swift           Airport / Runway / RunwayEnd / Frequency / LookupResult
  Data/AirportDatabase.swift    read-only SQLite3 C-API wrapper
  Data/AirportRepository.swift  resolveIdentifier(_:) + briefing assembly (§6)
  Decode/AbbreviationDecoder.swift   code → plain English (§5)
  Lookup/VoiceSeam.swift        documented deferred voice seam (§8)
  Views/                        ContentView, BriefingView, DecodedCode
  Resources/                    airports.sqlite, abbreviations.json (bundled)
OnFinalTests/                    decoder + resolveIdentifier tests
```

## Data layer choice

Uses the system **SQLite3 C API** directly — zero external dependencies, so
the project resolves and builds without Swift Package fetches. GRDB is a fine
swap if you want richer querying: add the package and replace
`AirportDatabase`; nothing else needs to change.

## Not a certified EFB

Educational/personal project. The data is not FAA-endorsed for operational
navigation.
