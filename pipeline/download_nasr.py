"""Download and unpack one FAA 28-Day NASR Subscription cycle.

Runs on a Mac (or any networked machine) at build time — never on device.
The shipped app is fully offline; this only feeds the build.

Usage:
    python download_nasr.py                 # uses config.NASR_CYCLE_EFFECTIVE
    python download_nasr.py --effective 2026-05-15
    python download_nasr.py --out pipeline/data/cycle

The FAA cycle is a single national ZIP. The CSV subscription stores the files
we need under a ``CSV_Data`` subfolder; we flatten the four we consume into the
output directory and print the effective date we actually pulled.
"""

from __future__ import annotations

import argparse
import io
import sys
import zipfile
from pathlib import Path
from urllib.request import Request, urlopen

import config

CYCLE_DIR = Path(__file__).parent / "data" / "cycle"


def download_zip(url: str) -> bytes:
    print(f"[download] GET {url}")
    req = Request(url, headers={"User-Agent": "OnFinal-pipeline/1.0"})
    with urlopen(req, timeout=120) as resp:  # noqa: S310 (trusted FAA host)
        data = resp.read()
    print(f"[download] received {len(data):,} bytes")
    return data


def extract_csvs(zip_bytes: bytes, out_dir: Path) -> list[Path]:
    """Pull the four CSVs we use out of the cycle ZIP, flattening any path."""
    wanted = {name.upper(): name for name in config.NASR_CSV_FILES}
    out_dir.mkdir(parents=True, exist_ok=True)
    written: list[Path] = []
    with zipfile.ZipFile(io.BytesIO(zip_bytes)) as zf:
        for info in zf.infolist():
            base = Path(info.filename).name.upper()
            if base in wanted:
                dest = out_dir / wanted[base]
                dest.write_bytes(zf.read(info))
                written.append(dest)
                print(f"[extract] {info.filename} -> {dest}")
    missing = set(wanted.values()) - {p.name for p in written}
    if missing:
        print(f"[extract] WARNING: not found in cycle: {sorted(missing)}",
              file=sys.stderr)
    return written


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--effective", default=config.NASR_CYCLE_EFFECTIVE,
                    help="28-day cycle effective date (YYYY-MM-DD)")
    ap.add_argument("--out", default=str(CYCLE_DIR),
                    help="output directory for extracted CSVs")
    args = ap.parse_args(argv)

    url = config.nasr_zip_url(args.effective)
    print(f"[cycle] effective date: {args.effective}")
    try:
        zip_bytes = download_zip(url)
    except Exception as exc:  # network/HTTP failure — surface it clearly
        print(f"[download] FAILED: {exc}", file=sys.stderr)
        print("[download] The FAA host may be blocked from this network. "
              "Run on a Mac/CI with outbound access, or build against the "
              "bundled sample fixture (see build_db.py --data-dir).",
              file=sys.stderr)
        return 1

    written = extract_csvs(zip_bytes, Path(args.out))
    print(f"[done] extracted {len(written)} CSV(s) to {args.out}")
    print(f"[done] feed build_db.py with: --data-dir {args.out} "
          f"--effective {args.effective}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
