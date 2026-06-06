"""Parse, filter, join, and normalize a NASR cycle into ``airports.sqlite``.

Pipeline (§2):
    APT_BASE / APT_RWY / APT_RWY_END / FRQ
      → filter by STATE_CODE (config.WESTERN_STATES)
      → join on SITE_NO (+ RWY_ID)
      → normalize → emit airports.sqlite + populate meta

The reader is tolerant of NASR header drift: each logical field maps to a list
of candidate CSV column names (real cycles and the bundled sample fixture both
work). Point ``--data-dir`` at either an extracted cycle or the sample.

Usage:
    python build_db.py                              # sample fixture -> out/
    python build_db.py --data-dir data/cycle --effective 2026-05-15
"""

from __future__ import annotations

import argparse
import csv
import datetime as dt
import sqlite3
from pathlib import Path

import config

HERE = Path(__file__).parent
SAMPLE_DIR = HERE / "data" / "sample"
OUT_DIR = HERE / "out"

# ---------------------------------------------------------------------------
# Schema (§4). Authoritative DDL — mirrored by the iOS data layer.
# ---------------------------------------------------------------------------
SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE airport (
    site_no       TEXT PRIMARY KEY,
    icao_id       TEXT,
    faa_id        TEXT NOT NULL,
    name          TEXT NOT NULL,
    state_code    TEXT NOT NULL,
    city          TEXT,
    elevation_ft  REAL,
    latitude      REAL,
    longitude     REAL,
    ownership     TEXT,
    facility_use  TEXT
);
CREATE INDEX idx_airport_faa  ON airport(faa_id);
CREATE INDEX idx_airport_icao ON airport(icao_id);

CREATE TABLE runway (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    site_no   TEXT NOT NULL REFERENCES airport(site_no),
    rwy_id    TEXT NOT NULL,
    length_ft INTEGER,
    width_ft  INTEGER,
    surface   TEXT
);
CREATE INDEX idx_runway_site ON runway(site_no);

CREATE TABLE runway_end (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    runway_id     INTEGER NOT NULL REFERENCES runway(id),
    end_id        TEXT NOT NULL,
    markings      TEXT,
    app_lighting  TEXT,
    edge_lighting TEXT
);
CREATE INDEX idx_rwyend_runway ON runway_end(runway_id);

CREATE TABLE frequency (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    site_no   TEXT NOT NULL REFERENCES airport(site_no),
    type      TEXT NOT NULL,
    value_mhz TEXT NOT NULL,
    label     TEXT
);
CREATE INDEX idx_freq_site ON frequency(site_no);

CREATE TABLE meta (
    nasr_cycle_effective TEXT,
    built_at             TEXT,
    states               TEXT
);
"""

# Logical field -> candidate CSV headers (uppercased). First non-empty wins.
APT_BASE_FIELDS = {
    "site_no": ["SITE_NO", "SITE_NUMBER"],
    "faa_id": ["ARPT_ID", "FAA_ID", "LOCATION_ID", "LOC_ID"],
    "icao_id": ["ICAO_ID"],
    "name": ["ARPT_NAME", "NAME"],
    "state_code": ["STATE_CODE", "STATE"],
    "city": ["CITY"],
    "elevation_ft": ["ELEV", "ELEVATION", "ELEV_FT"],
    "latitude": ["LAT_DECIMAL", "LATITUDE", "LAT_DD"],
    "longitude": ["LONG_DECIMAL", "LONGITUDE", "LONG_DD"],
    "ownership": ["OWNERSHIP_TYPE_CODE", "OWNERSHIP"],
    "facility_use": ["FACILITY_USE_CODE", "FACILITY_USE"],
}
APT_RWY_FIELDS = {
    "site_no": ["SITE_NO", "SITE_NUMBER"],
    "rwy_id": ["RWY_ID", "RUNWAY_ID"],
    "length_ft": ["RWY_LEN", "LENGTH", "RWY_LENGTH"],
    "width_ft": ["RWY_WIDTH", "WIDTH"],
    "surface": ["SURFACE_TYPE_CODE", "SURFACE_TYPE", "SURFACE"],
    "edge_lighting": ["RWY_LGT_INTENSITY", "RWY_EDGE_LGT", "EDGE_LIGHTING"],
}
APT_RWY_END_FIELDS = {
    "site_no": ["SITE_NO", "SITE_NUMBER"],
    "rwy_id": ["RWY_ID", "RUNWAY_ID"],
    "end_id": ["RWY_END_ID", "END_ID", "RWY_END_IDENT"],
    "markings": ["RWY_MARKING_TYPE_CODE", "MARKINGS", "MARKING"],
    "app_lighting": ["APCH_LGT_SYSTEM_CODE", "RWY_END_APCH_LGT_SYSTEM",
                     "APPROACH_LIGHTING"],
    "edge_lighting": ["RWY_END_LGT_INTENSITY", "EDGE_LIGHTING"],
}
FRQ_FIELDS = {
    "site_no": ["SITE_NO", "SITE_NUMBER"],
    "type": ["FREQ_TYPE", "TYPE"],
    "use_name": ["FREQ_USE_NAME", "FREQ_USE", "USE", "FACILITY_TYPE"],
    "value": ["FREQ", "FREQUENCY", "VALUE", "VALUE_MHZ"],
    "label": ["LABEL", "REMARK", "FREQ_USE_NAME"],
}

VALID_FREQ_TYPES = {"CTAF", "TOWER", "ATIS", "ASOS", "AWOS",
                    "UNICOM", "GCO", "RCO"}


def _read_rows(path: Path, fields: dict[str, list[str]]) -> list[dict]:
    """Read a CSV, resolving each logical field from its header aliases."""
    if not path.exists():
        print(f"[parse] WARNING: missing {path.name} — skipping")
        return []
    rows: list[dict] = []
    with path.open(newline="", encoding="utf-8-sig") as fh:
        reader = csv.DictReader(fh)
        for raw in reader:
            up = {(k or "").strip().upper(): (v or "").strip()
                  for k, v in raw.items()}
            rec: dict[str, str] = {}
            for logical, aliases in fields.items():
                rec[logical] = next(
                    (up[a] for a in aliases if up.get(a)), "")
            rows.append(rec)
    print(f"[parse] {path.name}: {len(rows)} rows")
    return rows


def _to_int(value: str) -> int | None:
    if not value:
        return None
    try:
        return int(round(float(value.replace(",", ""))))
    except ValueError:
        return None


def _to_float(value: str) -> float | None:
    if not value:
        return None
    try:
        return float(value.replace(",", ""))
    except ValueError:
        return None


def classify_frequency(use_name: str, explicit_type: str) -> str | None:
    """Map a NASR frequency use into one of VALID_FREQ_TYPES, or None to drop.

    Prefers an already-normalized FREQ_TYPE, otherwise pattern-matches the
    human use string (CTAF / UNICOM / TWR / ATIS / ASOS / AWOS / GCO / RCO).
    """
    if explicit_type.upper() in VALID_FREQ_TYPES:
        return explicit_type.upper()
    u = use_name.upper()
    # Order matters: check the most specific tokens first.
    if "CTAF" in u:
        return "CTAF"
    if "UNICOM" in u:
        return "UNICOM"
    if "ATIS" in u:
        return "ATIS"
    if "ASOS" in u:
        return "ASOS"
    if "AWOS" in u:
        return "AWOS"
    if "GCO" in u:
        return "GCO"
    if "RCO" in u:
        return "RCO"
    if "TWR" in u or "TOWER" in u or u in {"LCL", "LC", "LOCAL"}:
        return "TOWER"
    return None


def build(data_dir: Path, out_path: Path, effective: str,
          states: list[str]) -> dict:
    state_set = {s.upper() for s in states}

    base = _read_rows(data_dir / "APT_BASE.csv", APT_BASE_FIELDS)
    rwy = _read_rows(data_dir / "APT_RWY.csv", APT_RWY_FIELDS)
    rwy_end = _read_rows(data_dir / "APT_RWY_END.csv", APT_RWY_END_FIELDS)
    frq = _read_rows(data_dir / "FRQ.csv", FRQ_FIELDS)

    # Filter airports by state; keep the set of in-scope SITE_NOs for joins.
    airports = [r for r in base if r["state_code"].upper() in state_set]
    in_scope = {r["site_no"] for r in airports}
    print(f"[filter] {len(airports)}/{len(base)} airports in {sorted(state_set)}")

    # Runway-level edge lighting, for fallback when ends omit it.
    rwy_edge: dict[tuple[str, str], str] = {}
    for r in rwy:
        if r["edge_lighting"]:
            rwy_edge[(r["site_no"], r["rwy_id"])] = r["edge_lighting"]

    out_path.parent.mkdir(parents=True, exist_ok=True)
    if out_path.exists():
        out_path.unlink()
    con = sqlite3.connect(out_path)
    try:
        con.executescript(SCHEMA_SQL)

        con.executemany(
            "INSERT INTO airport (site_no, icao_id, faa_id, name, state_code, "
            "city, elevation_ft, latitude, longitude, ownership, facility_use)"
            " VALUES (?,?,?,?,?,?,?,?,?,?,?)",
            [(r["site_no"], r["icao_id"] or None, r["faa_id"], r["name"],
              r["state_code"].upper(), r["city"] or None,
              _to_float(r["elevation_ft"]), _to_float(r["latitude"]),
              _to_float(r["longitude"]), r["ownership"] or None,
              r["facility_use"] or None) for r in airports],
        )

        # Runways — map (site_no, rwy_id) -> runway PK for end joins.
        runway_pk: dict[tuple[str, str], int] = {}
        for r in rwy:
            if r["site_no"] not in in_scope or not r["rwy_id"]:
                continue
            cur = con.execute(
                "INSERT INTO runway (site_no, rwy_id, length_ft, width_ft, "
                "surface) VALUES (?,?,?,?,?)",
                (r["site_no"], r["rwy_id"], _to_int(r["length_ft"]),
                 _to_int(r["width_ft"]), r["surface"] or None),
            )
            runway_pk[(r["site_no"], r["rwy_id"])] = cur.lastrowid

        rwy_end_rows = []
        for r in rwy_end:
            key = (r["site_no"], r["rwy_id"])
            pk = runway_pk.get(key)
            if pk is None:
                continue  # end with no parent runway in scope
            edge = r["edge_lighting"] or rwy_edge.get(key, "")
            rwy_end_rows.append(
                (pk, r["end_id"], r["markings"] or None,
                 r["app_lighting"] or None, edge or None))
        con.executemany(
            "INSERT INTO runway_end (runway_id, end_id, markings, "
            "app_lighting, edge_lighting) VALUES (?,?,?,?,?)", rwy_end_rows)

        freq_rows = []
        for r in frq:
            if r["site_no"] not in in_scope:
                continue
            ftype = classify_frequency(r["use_name"], r["type"])
            if not ftype or not r["value"]:
                continue
            freq_rows.append(
                (r["site_no"], ftype, r["value"], r["label"] or None))
        con.executemany(
            "INSERT INTO frequency (site_no, type, value_mhz, label) "
            "VALUES (?,?,?,?)", freq_rows)

        con.execute(
            "INSERT INTO meta (nasr_cycle_effective, built_at, states) "
            "VALUES (?,?,?)",
            (effective, dt.datetime.now(dt.timezone.utc).isoformat(),
             ",".join(sorted(state_set))))
        con.commit()

        counts = {
            "airports": len(airports),
            "runways": len(runway_pk),
            "runway_ends": len(rwy_end_rows),
            "frequencies": len(freq_rows),
        }
    finally:
        con.close()

    print(f"[emit] {out_path}  {counts}")
    return counts


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--data-dir", default=str(SAMPLE_DIR),
                    help="dir with APT_BASE/APT_RWY/APT_RWY_END/FRQ CSVs")
    ap.add_argument("--out", default=str(OUT_DIR / "airports.sqlite"))
    ap.add_argument("--effective", default=config.NASR_CYCLE_EFFECTIVE)
    ap.add_argument("--states", default=None,
                    help="comma list override (default config.WESTERN_STATES)")
    args = ap.parse_args(argv)

    states = (args.states.split(",") if args.states else config.WESTERN_STATES)
    build(Path(args.data_dir), Path(args.out), args.effective, states)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
