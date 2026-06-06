"""Emit ``abbreviations.json`` — the static AIM/Chart-Supplement decoder (§5).

A flat ``code -> {category, expansion}`` map, categorized so the UI can pick
the right table (lighting vs. surface codes can collide). Curated once here;
shipped with the app and never fetched at runtime.

Usage:
    python build_abbreviations.py            # -> out/abbreviations.json
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

OUT_DIR = Path(__file__).parent / "out"

# code -> (category, expansion). Source: AIM + Chart Supplement legends.
_ABBREVIATIONS: dict[str, tuple[str, str]] = {
    # --- runway edge lighting -------------------------------------------
    "HIRL": ("lighting", "High Intensity Runway Lights"),
    "MIRL": ("lighting", "Medium Intensity Runway Lights"),
    "LIRL": ("lighting", "Low Intensity Runway Lights"),
    "PCL":  ("lighting", "Pilot Controlled Lighting"),
    "PAPI": ("lighting", "Precision Approach Path Indicator"),
    "VASI": ("lighting", "Visual Approach Slope Indicator"),
    "REIL": ("lighting", "Runway End Identifier Lights"),
    "NSTD": ("lighting", "Non-Standard Lighting"),
    "NONE": ("lighting", "No Lighting"),

    # --- approach lighting systems --------------------------------------
    "MALSR": ("approach_lighting",
              "Medium Intensity Approach Lighting System with Runway "
              "Alignment Indicator Lights"),
    "MALSF": ("approach_lighting",
              "Medium Intensity Approach Lighting System with Sequenced "
              "Flashing Lights"),
    "MALS":  ("approach_lighting",
              "Medium Intensity Approach Lighting System"),
    "SSALR": ("approach_lighting",
              "Simplified Short Approach Lighting System with Runway "
              "Alignment Indicator Lights"),
    "SSALF": ("approach_lighting",
              "Simplified Short Approach Lighting System with Sequenced "
              "Flashing Lights"),
    "ALSF1": ("approach_lighting",
              "Approach Lighting System with Sequenced Flashing Lights (Cat I)"),
    "ALSF2": ("approach_lighting",
              "Approach Lighting System with Sequenced Flashing Lights "
              "(Cat II)"),
    "ODALS": ("approach_lighting", "Omnidirectional Approach Lighting System"),
    "RAIL":  ("approach_lighting", "Runway Alignment Indicator Lights"),

    # --- runway surface --------------------------------------------------
    "ASPH": ("surface", "Asphalt"),
    "CONC": ("surface", "Concrete"),
    "TURF": ("surface", "Turf / Grass"),
    "GRVL": ("surface", "Gravel"),
    "DIRT": ("surface", "Dirt"),
    "WATER": ("surface", "Water"),
    "GRASS": ("surface", "Grass"),
    "ASPH-CONC": ("surface", "Asphalt over Concrete"),
    "ASPH-G": ("surface", "Asphalt, Good condition"),
    "CONC-G": ("surface", "Concrete, Good condition"),

    # --- runway markings -------------------------------------------------
    "PIR": ("marking", "Precision Instrument Markings"),
    "NPI": ("marking", "Non-Precision Instrument Markings"),
    "BSC": ("marking", "Basic Markings"),
    "NRS": ("marking", "Numbers Only Markings"),
    "NSTD-M": ("marking", "Non-Standard Markings"),

    # --- ownership / facility use (raw NASR codes) ----------------------
    "PU": ("ownership", "Publicly Owned"),
    "PR": ("ownership", "Privately Owned"),
    "MA": ("ownership", "Military (Army)"),
    "MN": ("ownership", "Military (Navy)"),
    "MR": ("ownership", "Military (Air Force)"),
    "PUBLIC": ("facility_use", "Open to the Public"),
    "PRIVATE": ("facility_use", "Private Use"),

    # --- frequency / service types --------------------------------------
    "CTAF": ("frequency", "Common Traffic Advisory Frequency"),
    "UNICOM": ("frequency", "Universal Communications (Aeronautical Advisory)"),
    "ATIS": ("frequency", "Automatic Terminal Information Service"),
    "ASOS": ("frequency", "Automated Surface Observing System"),
    "AWOS": ("frequency", "Automated Weather Observing System"),
    "TOWER": ("frequency", "Air Traffic Control Tower"),
    "GCO": ("frequency", "Ground Communication Outlet"),
    "RCO": ("frequency", "Remote Communications Outlet"),
}


def build_map() -> dict[str, dict[str, str]]:
    return {code: {"category": cat, "expansion": exp}
            for code, (cat, exp) in _ABBREVIATIONS.items()}


def decode(code: str, category: str | None = None,
           table: dict[str, dict[str, str]] | None = None) -> str:
    """Pure-Python mirror of the Swift AbbreviationDecoder (for parity tests).

    Returns the expansion, or the raw code unchanged if unknown. When a
    category is supplied it must also match (lighting vs. surface collisions).
    """
    table = table if table is not None else build_map()
    key = (code or "").strip().upper()
    entry = table.get(key)
    if entry and (category is None or entry["category"] == category):
        return entry["expansion"]
    return code


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", default=str(OUT_DIR / "abbreviations.json"))
    args = ap.parse_args(argv)

    out = Path(args.out)
    out.parent.mkdir(parents=True, exist_ok=True)
    data = build_map()
    out.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    print(f"[emit] {out}  ({len(data)} codes)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
