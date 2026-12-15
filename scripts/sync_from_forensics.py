"""Sync verified 32-year MMA biomechanics CSVs from sports-forensics into typed Zstd Parquet."""
from __future__ import annotations

import sys
from pathlib import Path
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from takedown_py.paths import DATA_DIR, FORENSICS_DIR


def main() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    bouts_csv = FORENSICS_DIR / "mma_32yr_master.csv"
    segs_csv = FORENSICS_DIR / "mma_32yr_segments.csv"

    if not bouts_csv.exists():
        print(f"Upstream MMA master not yet generated ({bouts_csv}) — run tonight's 5 PM GPU scrape first!")
        return

    bouts = pd.read_csv(bouts_csv)
    if "cv_valid" in bouts.columns:
        bouts = bouts[bouts["cv_valid"] == True].reset_index(drop=True)
    bouts_pq = DATA_DIR / "cv_bouts.parquet"
    bouts.to_parquet(bouts_pq, index=False, compression="zstd")
    print(f"Synced {len(bouts):,} valid MMA bouts -> {bouts_pq} ({bouts_pq.stat().st_size / 1024:.1f} KB)")

    if segs_csv.exists():
        segs = pd.read_csv(segs_csv)
        if "bout_id" in segs.columns:
            segs = segs[segs["bout_id"].isin(set(bouts["bout_id"]))].reset_index(drop=True)
        segs_pq = DATA_DIR / "cv_segments.parquet"
        segs.to_parquet(segs_pq, index=False, compression="zstd")
        print(f"Synced {len(segs):,} MMA round segments -> {segs_pq} ({segs_pq.stat().st_size / 1024:.1f} KB)")


if __name__ == "__main__":
    main()
