"""Validation gate (§3, §10): build the sample fixture and assert KCXP.

KCXP (Carson, NV) must resolve with elevation ~4,704 ft and runway 09/27
~6,101 x 75 ft. Also exercises joins, frequency classification, and the
runway-level edge-lighting fallback.
"""

import sqlite3
from pathlib import Path

import pytest

import build_db
import config

SAMPLE = Path(__file__).resolve().parent.parent / "pipeline" / "data" / "sample"


@pytest.fixture(scope="module")
def db(tmp_path_factory):
    out = tmp_path_factory.mktemp("db") / "airports.sqlite"
    build_db.build(SAMPLE, out, effective="2026-05-15",
                   states=config.WESTERN_STATES)
    con = sqlite3.connect(out)
    con.row_factory = sqlite3.Row
    yield con
    con.close()


def test_kcxp_airport_row(db):
    row = db.execute(
        "SELECT * FROM airport WHERE faa_id = 'CXP'").fetchone()
    assert row is not None, "KCXP not found"
    assert row["icao_id"] == "KCXP"
    assert row["name"] == "CARSON"
    assert row["state_code"] == "NV"
    assert row["city"] == "CARSON CITY"
    assert row["elevation_ft"] == pytest.approx(4704, abs=1)


def test_kcxp_runway_dimensions(db):
    rwy = db.execute(
        "SELECT r.* FROM runway r JOIN airport a ON a.site_no = r.site_no "
        "WHERE a.faa_id = 'CXP'").fetchone()
    assert rwy["rwy_id"] == "09/27"
    assert rwy["length_ft"] == 6101
    assert rwy["width_ft"] == 75
    assert rwy["surface"] == "ASPH"


def test_kcxp_runway_ends(db):
    ends = db.execute(
        "SELECT e.end_id, e.edge_lighting, e.markings FROM runway_end e "
        "JOIN runway r ON r.id = e.runway_id "
        "JOIN airport a ON a.site_no = r.site_no "
        "WHERE a.faa_id = 'CXP' ORDER BY e.end_id").fetchall()
    assert [e["end_id"] for e in ends] == ["09", "27"]
    assert all(e["edge_lighting"] == "MIRL" for e in ends)


def test_kcxp_frequencies_classified(db):
    freqs = {r["type"]: r["value_mhz"] for r in db.execute(
        "SELECT f.type, f.value_mhz FROM frequency f "
        "JOIN airport a ON a.site_no = f.site_no WHERE a.faa_id = 'CXP'")}
    assert freqs["CTAF"] == "122.700"      # text preserves trailing zero
    assert freqs["UNICOM"] == "122.700"
    assert freqs["AWOS"] == "118.275"      # classified from use name, no type
    assert freqs["RCO"] == "122.200"


def test_unclassifiable_frequency_dropped(db):
    # KRNO's "APCH/DEP" row is not one of the valid types and must be dropped.
    types = {r["type"] for r in db.execute("SELECT DISTINCT type FROM frequency")}
    assert "APCH/DEP" not in types
    assert types <= build_db.VALID_FREQ_TYPES


def test_edge_lighting_runway_level_fallback(db):
    # KSQL runway ends leave edge lighting blank; it must fall back to the
    # runway-level MIRL.
    ends = db.execute(
        "SELECT e.edge_lighting FROM runway_end e "
        "JOIN runway r ON r.id = e.runway_id "
        "JOIN airport a ON a.site_no = r.site_no "
        "WHERE a.faa_id = 'SQL'").fetchall()
    assert ends and all(e["edge_lighting"] == "MIRL" for e in ends)


def test_state_filter_excludes_out_of_region(db):
    states = {r["state_code"] for r in db.execute(
        "SELECT DISTINCT state_code FROM airport")}
    assert states <= set(config.WESTERN_STATES)


def test_meta_populated(db):
    meta = db.execute("SELECT * FROM meta").fetchone()
    assert meta["nasr_cycle_effective"] == "2026-05-15"
    assert meta["built_at"]
    assert "NV" in meta["states"] and "CA" in meta["states"]
