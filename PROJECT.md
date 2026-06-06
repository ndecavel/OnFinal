# OnFinal — Offline Airport Briefing (iPad MVP)

## One-line summary
Type an airport identifier and get a structured, offline briefing of the FAA information needed to land there — frequencies, runways, lighting, elevation — with FAA abbreviations decoded into plain English.

## Goal & non-goals
**Goal (v1):** A native iPadOS app that takes a typed airport identifier, looks it up in a bundled offline dataset, and renders a single briefing card with the operationally relevant fields and inline abbreviation decoding.

**Non-goals (v1) — explicitly deferred:**
- Voice input / NATO phonetic parsing (architecture must leave a seam for it; see §8).
- Rendering the FAA airport diagram image.
- Any LLM / "explain this to me" layer.
- Live network calls at runtime. The shipped app is fully offline.
- Certified EFB use. This is a personal/educational project, **not** an approved electronic flight bag, and the data sources are not FAA-endorsed for production navigation.

## Confirmed scope decisions
- **Platform:** native iPadOS, SwiftUI, iPad-first.
- **Input:** single text field (no voice in v1). Accepts ICAO form (`KCXP`) and FAA form (`CXP`).
- **Data:** fully bundled, read-only SQLite, generated offline by a Python build pipeline.
- **Geography:** Western US only (approximates the SW + NW Chart Supplement volumes). Filtered at build time by state — one config constant, easy to widen.
- **Output:** structured fields + decoded abbreviations. No diagram, no LLM.

---

## 1. Data sources

### 1a. FAA 28-Day NASR Subscription (structured data)
Free national dataset, published every 28 days in CSV. **This is the source of all structured fields.** The pipeline downloads one cycle and filters by state.

CSV files used (join key `SITE_NO`, plus `RWY_ID` for runway-end joins):

| File | Provides |
|---|---|
| `APT_BASE.csv` | Airport name, identifiers, `STATE_CODE`, elevation, ownership/use, lat/long |
| `APT_RWY.csv` | Per-runway length, width, surface |
| `APT_RWY_END.csv` | Per-runway-end lighting, markings, approach lighting system |
| `FRQ.csv` | Frequencies — CTAF/UNICOM, tower, ATIS, ASOS/AWOS, RCO/GCO (note: frequency data is **not** in the airport file; it lives here) |

> Important: NASR is a single national file — it is **not** split by Chart Supplement book. The Western-US scope is achieved by filtering `STATE_CODE` at build time (see §3).

### 1b. AIM abbreviation/legend tables (decoder data)
The Aeronautical Information Manual and Chart Supplement legends define the abbreviations on the data (e.g. `MIRL`, `PCL`, `PAPI`). Preprocessed **once** into a static `abbreviations.json` shipped with the app. Not fetched at runtime.

---

## 2. Architecture overview
```
BUILD TIME (Python, on Mac — not on device)
  download NASR cycle
    → parse APT_BASE / APT_RWY / APT_RWY_END / FRQ
    → filter by STATE_CODE (Western US)
    → join on SITE_NO (+ RWY_ID)
    → normalize → emit airports.sqlite
RUNTIME (Swift, on iPad — fully offline)
  text field  → resolveIdentifier(String) -> Airport?
              → read-only SQLite query
              → AbbreviationDecoder (abbreviations.json)
              → SwiftUI briefing card
```
Two independent deliverables: a **Python data pipeline** and the **SwiftUI app** that bundles its output.

---

## 3. Western-US state filter (config constant)
Define once so scope is a one-line change. See `pipeline/config.py`.

---

## 4. Target SQLite schema (`airports.sqlite`)
Read-only at runtime. See `pipeline/build_db.py` (`SCHEMA_SQL`) for the authoritative DDL.

> Store frequency values as TEXT to avoid float rounding (e.g. `122.80`).

---

## 5. Abbreviation decoder (`abbreviations.json`)
Flat key→object map, categorized so the UI can apply the right table (lighting codes vs. surface codes can collide). See `pipeline/build_abbreviations.py`.

`AbbreviationDecoder.decode(code, category?) -> String` returns the expansion or falls back to the raw code if unknown.

---

## 6. Lookup behaviour (`resolveIdentifier`)
`resolveIdentifier(raw: String) -> LookupResult`, with result states **Found**, **Not found**, and **Out of region**. This function is the seam the future voice layer plugs into (see §8).

---

## 7. Briefing UI (single scrollable card)
1. **Header** — `FAA_ID` / `ICAO_ID`, airport name, city/state, field elevation (ft).
2. **Frequencies** — grouped by type; CTAF/UNICOM and tower most prominent.
3. **Runways** — per runway: identifier, length × width, decoded surface; per-end markings, edge lighting, approach lighting.
4. **Data currency footer** — NASR cycle effective date from `meta`.

Any abbreviation is tappable → expands to its plain-English expansion. Use `AbbreviationDecoder` for all code→text rendering.

---

## 8. Deferred voice layer (document the seam, don't build)
Leave `resolveIdentifier(String)` as the single entry point:
```
SFSpeechRecognizer (requiresOnDeviceRecognition = true)
  → push-to-talk transcript
  → NATO phonetic parser ("Kilo Charlie X-ray Papa" -> "KCXP")
  → resolveIdentifier(...)   <-- same function v1 already uses
```

---

## 9. Repo layout
```
onfinal/
├── PROJECT.md
├── pipeline/                 # Python build tooling (runs on Mac)
│   ├── config.py
│   ├── download_nasr.py
│   ├── build_db.py
│   ├── build_abbreviations.py
│   ├── data/sample/          # offline fixture NASR cycle (incl. KCXP)
│   └── out/                  # airports.sqlite + abbreviations.json (gitignored)
├── tests/
│   ├── test_build_db.py      # validate KCXP row
│   └── test_decoder.py
└── ios/
    └── OnFinal/              # SwiftUI app; bundles out/ artifacts read-only
```

See `README.md` for build/run instructions.
