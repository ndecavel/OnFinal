"""Tests for the abbreviation decoder data and lookup semantics (§5)."""

import json

import build_abbreviations as ab


def test_known_codes_present():
    table = ab.build_map()
    for code in ["MIRL", "HIRL", "PCL", "PAPI", "MALSR", "ASPH", "CONC"]:
        assert code in table, f"{code} missing from abbreviations"
        assert table[code]["expansion"]
        assert table[code]["category"]


def test_decode_returns_expansion():
    assert ab.decode("MIRL") == "Medium Intensity Runway Lights"
    assert ab.decode("ASPH") == "Asphalt"
    assert ab.decode("MALSR").startswith("Medium Intensity Approach Lighting")


def test_decode_is_case_insensitive():
    assert ab.decode("mirl") == ab.decode("MIRL")
    assert ab.decode("  hirl ") == "High Intensity Runway Lights"


def test_unknown_code_falls_back_to_raw():
    assert ab.decode("ZZZZ") == "ZZZZ"
    assert ab.decode("") == ""


def test_category_disambiguation():
    # ASPH is a surface, not a lighting code: a lighting-scoped decode of a
    # surface code falls back to the raw token.
    assert ab.decode("ASPH", category="surface") == "Asphalt"
    assert ab.decode("ASPH", category="lighting") == "ASPH"


def test_categories_are_known():
    allowed = {"lighting", "approach_lighting", "surface", "marking",
               "ownership", "facility_use", "frequency"}
    for code, entry in ab.build_map().items():
        assert entry["category"] in allowed, f"{code}: {entry['category']}"


def test_emitted_json_is_valid(tmp_path):
    out = tmp_path / "abbreviations.json"
    ab.main(["--out", str(out)])
    data = json.loads(out.read_text())
    assert data["MIRL"]["expansion"] == "Medium Intensity Runway Lights"
    assert all({"category", "expansion"} <= e.keys() for e in data.values())
