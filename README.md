# OnFinal — Offline Airport Briefing (iPad MVP)

Type an airport identifier, get a structured **offline** briefing of the FAA
information needed to land there — frequencies, runways, lighting, elevation —
with FAA abbreviations decoded into plain English.

> Educational/personal project. **Not** an approved electronic flight bag; the
> data is not FAA-endorsed for operational navigation.

See [PROJECT.md](PROJECT.md) for the full spec.

## Two deliverables

| Part | What | Where |
|---|---|---|
| **Pipeline** | Python build tooling: downloads a NASR cycle, filters to the Western US, joins, emits `airports.sqlite` + `abbreviations.json` | [`pipeline/`](pipeline/) |
| **App** | SwiftUI iPadOS app that bundles those artifacts read-only and renders the briefing card | [`ios/`](ios/) |

## Quick start (pipeline)

No third-party Python deps — standard library only (`pytest` for tests).

```bash
cd pipeline
python build_db.py            # builds out/airports.sqlite from the offline sample fixture
python build_abbreviations.py # builds out/abbreviations.json
cd .. && python -m pytest tests/ -q
```

The bundled **sample fixture** (`pipeline/data/sample/`) lets everything build
and the validation gate pass with no network. To build from a real FAA cycle:

```bash
cd pipeline
python download_nasr.py --effective 2026-05-15      # needs outbound access to nfdc.faa.gov
python build_db.py --data-dir data/cycle --effective 2026-05-15
```

Widen geography in one line via `WESTERN_STATES` in `pipeline/config.py`.

## Quick start (app)

macOS + Xcode. See [`ios/README.md`](ios/README.md):

```bash
cd ios && ./copy_artifacts.sh && xcodegen generate && open OnFinal.xcodeproj
```

## Validation gate

`tests/test_build_db.py` asserts the spec's gate: **KCXP** (Carson, NV)
resolves with elevation ≈ 4,704 ft and runway **09/27 ≈ 6,101 × 75 ft**.

## Make targets

```bash
make db        # build sqlite + abbreviations from the sample fixture
make test      # run the pipeline tests
make ios-sync  # copy artifacts into the iOS app bundle
```
