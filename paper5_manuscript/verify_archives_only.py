#!/usr/bin/env python3
"""Read-only verification of the exact historical public ZIP archives.
No network access, extraction, aggregation, model code, fitting or prediction.
Usage from repository root:
  python paper5_manuscript/verify_archives_only.py --cache /path/to/raw
Exit 0 = all 71 archived input ZIPs match; 1 = missing/corrupt file(s).
The list includes only previously used dates, with original pinned SHA-256.
"""
import argparse
import csv
import hashlib
from pathlib import Path
import re

DEFAULT_MANIFEST = Path(__file__).resolve().with_name("RAW_ARCHIVE_MANIFEST.csv")
EXPECTED = ([f"{y:04d}-{m:02d}" for y in range(2023, 2027)
             for m in range(1, 12 if y == 2026 else 13)]
            + [f"2026-12-{d:02d}" for d in range(1, 25)])

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--cache", type=Path, required=True,
                   help="Directory of historical raw ZIPs; never written to.")
    p.add_argument("--manifest", type=Path, default=DEFAULT_MANIFEST)
    args = p.parse_args()
    with args.manifest.open(newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    if [r["date"] for r in rows] != EXPECTED:
        raise ValueError("Manifest must contain precisely the 71 frozen dates in order.")
    result = {"PASS": 0, "MISSING": 0, "MISMATCH": 0}
    for r in rows:
        key, expected_hash, url = r["date"], r["sha256"], r["url"]
        filename = f"BTCUSDT-5m-{key}.zip"
        frequency = "monthly" if len(key) == 7 else "daily"
        expected_url = f"https://data.binance.vision/data/spot/{frequency}/klines/BTCUSDT/5m/{filename}"
        if (r["interval"] != "5m" or url != expected_url or
                not re.fullmatch(r"[a-f0-9]{64}", expected_hash) or int(r["bytes"]) <= 0):
            raise ValueError(f"Invalid manifest entry: {key}")
        path = args.cache / filename
        if not path.is_file():
            status = "MISSING"
        else:
            with path.open("rb") as f:
                observed = hashlib.file_digest(f, "sha256").hexdigest()
            status = "PASS" if (observed == expected_hash and path.stat().st_size == int(r["bytes"])) else "MISMATCH"
        result[status] += 1
        print(f"{status:8s} {filename}")
    print("SUMMARY:", result)
    return 0 if result["PASS"] == len(EXPECTED) else 1

if __name__ == "__main__":
    raise SystemExit(main())
