# Sample NASR fixture

A tiny, hand-built stand-in for one extracted FAA 28-Day NASR cycle, used so
the pipeline, validation gate (KCXP), and tests run fully offline.

The column headers mirror the real NASR CSV subscription closely enough that
`build_db.py`'s alias-based reader handles both this fixture and a real
extracted cycle. To build against a real cycle instead:

```
python download_nasr.py --effective YYYY-MM-DD
python build_db.py --data-dir data/cycle --effective YYYY-MM-DD
```

Airports included: KCXP (Carson City, NV — gate), KRNO (Reno/Tahoe, towered),
KTRK (Truckee, CA), KSQL (San Carlos, CA). Values are representative, not
operational.
