"""Build-time configuration for the OnFinal NASR pipeline.

Everything that controls *scope* lives here so widening coverage or pinning a
new cycle is a one-line change.
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# Geographic scope (§3). Western US — approximates the SW + NW Chart
# Supplement volumes. Filtered against APT_BASE.STATE_CODE at build time.
# Uncomment CO/NM to cover the full Southwest book.
# ---------------------------------------------------------------------------
WESTERN_STATES: list[str] = [
    "CA", "NV", "AZ", "UT", "OR", "WA", "ID", "MT", "WY",
    # "CO", "NM",   # optional full-SW additions
]

# ---------------------------------------------------------------------------
# NASR cycle (§11). The 28-Day Subscription is published as a single national
# ZIP. Pin the effective date of the cycle you want; download_nasr.py builds
# the URL and prints the effective date it actually pulled.
#
# Cycles are every 28 days. Update NASR_CYCLE_EFFECTIVE to the Thursday
# effective date of the cycle you intend to ship.
# ---------------------------------------------------------------------------
NASR_CYCLE_EFFECTIVE = "2026-05-15"  # YYYY-MM-DD, FAA 28-day effective date

# Official FAA distribution host. The pipeline assembles the per-cycle URL
# from the effective date below.
NASR_BASE_URL = "https://nfdc.faa.gov/webContent/28DaySub"


def nasr_zip_url(effective: str = NASR_CYCLE_EFFECTIVE) -> str:
    """Return the FAA download URL for the given 28-day effective date."""
    return f"{NASR_BASE_URL}/28DaySubscription_Effective_{effective}.zip"


# CSV files we actually consume from the cycle (§1a).
NASR_CSV_FILES = ["APT_BASE.csv", "APT_RWY.csv", "APT_RWY_END.csv", "FRQ.csv"]
