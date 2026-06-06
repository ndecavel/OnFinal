#!/usr/bin/env bash
# Copy the pipeline's build outputs into the app's bundled Resources (§2).
# Run after rebuilding the database: `pipeline/ $ python build_db.py && python build_abbreviations.py`
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
out="$here/../pipeline/out"
dest="$here/OnFinal/Resources"

mkdir -p "$dest"
for f in airports.sqlite abbreviations.json; do
  if [[ ! -f "$out/$f" ]]; then
    echo "missing $out/$f — run the pipeline first" >&2
    exit 1
  fi
  cp "$out/$f" "$dest/$f"
  echo "copied $f -> $dest/"
done
