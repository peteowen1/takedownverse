"""Ingest full historical UFCStats fight ledger (1993-present) and compute MMA Elo ratings.

Pure-CPU ingestion from the public open-source `Greco1899/scrape_ufc_stats` mirror
(sourced from ufcstats.com). Writes typed Zstd Parquet files:
  - takedowndata/fights.parquet       (chronological rated UFC bouts, NC excluded)
  - takedowndata/elo_ratings.parquet  (sequential MMA Elo via takedown_py.calculate_mma_elo)
"""
from __future__ import annotations

import argparse
import io
import re
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from takedown_py.paths import DATA_DIR, ROOT
from takedown_py.ratings import calculate_mma_elo

RAW_BASE = "https://raw.githubusercontent.com/Greco1899/scrape_ufc_stats/main"
EVENT_CSV_URL = f"{RAW_BASE}/ufc_event_details.csv"
RESULTS_CSV_URL = f"{RAW_BASE}/ufc_fight_results.csv"
CACHE_DIR = ROOT / "raw_cache" / "ufcstats"

TIMEOUT_S = 45
HEADERS = {"User-Agent": "takedownverse-ingest/1.0 (+https://github.com/peteowen1/takedownverse)"}


def fetch_csv(url: str, cache_name: str, refresh: bool = False) -> pd.DataFrame:
    """Download a raw CSV with local disk caching in raw_cache/."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cache_path = CACHE_DIR / cache_name
    if cache_path.exists() and not refresh:
        return pd.read_csv(cache_path)

    resp = requests.get(url, headers=HEADERS, timeout=TIMEOUT_S)
    resp.raise_for_status()
    cache_path.write_text(resp.text, encoding="utf-8")
    return pd.read_csv(io.StringIO(resp.text))


def _norm_ws(s: pd.Series) -> pd.Series:
    return s.fillna("").astype(str).str.strip().str.replace(r"\s+", " ", regex=True)


def normalize_method(raw_method: str) -> str:
    """Map UFCStats method strings to canonical takedown Elo method codes."""
    m = str(raw_method).strip().upper()
    if "KO" in m:
        return "KO/TKO"
    if "SUB" in m:
        return "SUB"
    if "DECISION" in m:
        return "DEC"
    if "DQ" in m:
        return "DQ"
    return "OTHER"


def parse_weight_class(raw_wc: str) -> tuple[str, bool, bool]:
    """Extract canonical weight class, is_title_bout, and is_womens flags."""
    wc = str(raw_wc).strip()
    is_title = "title" in wc.lower()
    is_womens = "women's" in wc.lower() or "womens" in wc.lower()
    clean = re.sub(r"\bUFC\b", "", wc, flags=re.I)
    clean = re.sub(r"\bInterim\b", "", clean, flags=re.I)
    clean = re.sub(r"\bTitle\b", "", clean, flags=re.I)
    clean = re.sub(r"\bTournament\b", "", clean, flags=re.I)
    clean = re.sub(r"\bUltimate Fighter\b.*?\b", "", clean, flags=re.I)
    clean = re.sub(r"\bBout\b", "", clean, flags=re.I)
    clean = re.sub(r"\s+", " ", clean).strip(" -:")
    if not clean:
        clean = "Openweight"
    return clean, is_title, is_womens


def build_fights_table(events_raw: pd.DataFrame, results_raw: pd.DataFrame) -> tuple[pd.DataFrame, int]:
    """Clean, join, and chronologically order UFCStats bouts for Elo & modeling."""
    ev = events_raw.copy()
    ev["event_key"] = _norm_ws(ev["EVENT"])
    ev["date_parsed"] = pd.to_datetime(ev["DATE"].astype(str).str.strip(), format="mixed", errors="coerce")
    ev["location"] = _norm_ws(ev["LOCATION"])
    ev_dedup = ev.drop_duplicates(subset=["event_key"], keep="first")[["event_key", "date_parsed", "location"]]

    res = results_raw.copy()
    res["source_row"] = np.arange(len(res), dtype=np.int64)
    res["event"] = _norm_ws(res["EVENT"])
    res["event_key"] = res["event"]

    df = res.merge(ev_dedup, on="event_key", how="left")

    # Fallback for any slight event-name mismatch: file is reverse-chronological, so backfill/ffill from adjacent events
    if df["date_parsed"].isna().any():
        df["date_parsed"] = df["date_parsed"].bfill().ffill()

    # Split "Fighter A vs. Fighter B"
    bout_split = df["BOUT"].astype(str).str.split(" vs. ", n=1, expand=True)
    df["fighter_a"] = _norm_ws(bout_split[0])
    df["fighter_b"] = _norm_ws(bout_split[1])

    # Parse outcome ("W/L", "L/W", "D/D", "NC/NC")
    outcome_clean = _norm_ws(df["OUTCOME"]).str.upper()
    outcome_map = {"W/L": 1.0, "L/W": 0.0, "D/D": 0.5}
    df["result_a"] = outcome_clean.map(outcome_map)
    n_excluded_nc = int(df["result_a"].isna().sum())

    # Keep only valid rated bouts (decided or drawn) with non-empty fighters
    df = df[
        df["result_a"].notna()
        & (df["fighter_a"] != "")
        & (df["fighter_b"] != "")
        & (df["fighter_a"] != df["fighter_b"])
    ].copy()

    df["outcome"] = np.where(
        df["result_a"] == 1.0,
        "W",
        np.where(df["result_a"] == 0.0, "L", "D"),
    )
    df["winner"] = np.where(
        df["result_a"] == 1.0,
        df["fighter_a"],
        np.where(df["result_a"] == 0.0, df["fighter_b"], "Draw"),
    )

    df["method_detail"] = _norm_ws(df["METHOD"])
    df["method"] = df["method_detail"].map(normalize_method)

    wc_parsed = df["WEIGHTCLASS"].map(parse_weight_class)
    df["weight_class"] = [w[0] for w in wc_parsed]
    df["is_title_bout"] = [w[1] for w in wc_parsed]
    df["is_womens"] = [w[2] for w in wc_parsed]

    df["round"] = pd.to_numeric(df["ROUND"], errors="coerce").astype("Int64")
    df["time"] = _norm_ws(df["TIME"])
    df["time_format"] = _norm_ws(df["TIME FORMAT"])
    df["referee"] = _norm_ws(df["REFEREE"])
    df["details"] = _norm_ws(df["DETAILS"])
    df["fight_url"] = _norm_ws(df["URL"])
    df["fight_id"] = df["fight_url"].str.rstrip("/").str.split("/").str[-1]

    df["date"] = df["date_parsed"].dt.strftime("%Y-%m-%d")
    df["year"] = df["date_parsed"].dt.year.astype("int32")

    # Chronological order: ascending date; within the same event, UFCStats lists
    # main event first (smaller source_row), so descending source_row = true bout order.
    df = df.sort_values(["date_parsed", "source_row"], ascending=[True, False]).reset_index(drop=True)

    cols = [
        "fight_id",
        "date",
        "year",
        "event",
        "location",
        "weight_class",
        "is_title_bout",
        "is_womens",
        "fighter_a",
        "fighter_b",
        "result_a",
        "outcome",
        "winner",
        "method",
        "method_detail",
        "round",
        "time",
        "time_format",
        "referee",
        "details",
        "fight_url",
    ]
    out = df[cols].copy()
    out["result_a"] = out["result_a"].astype("float64")
    out["is_title_bout"] = out["is_title_bout"].astype("bool")
    out["is_womens"] = out["is_womens"].astype("bool")
    return out, n_excluded_nc


def enrich_elo_table(fights: pd.DataFrame, elo_df: pd.DataFrame) -> pd.DataFrame:
    """Add fighter career record, peak Elo, active status, and primary division."""
    # Track chronological peak Elo using identical formula
    ratings: dict[str, float] = {}
    peak: dict[str, float] = {}
    k, finish_mult, init_elo = 36.0, 1.25, 1500.0
    for row in fights.itertuples(index=False):
        fa, fb, sa = str(row.fighter_a), str(row.fighter_b), float(row.result_a)
        ra = ratings.get(fa, init_elo)
        rb = ratings.get(fb, init_elo)
        ea = 1.0 / (1.0 + 10.0 ** ((rb - ra) / 400.0))
        meth = str(row.method).upper()
        is_fin = ("KO" in meth or "SUB" in meth) and sa != 0.5
        k_eff = k * finish_mult if is_fin else k
        ra_new = ra + k_eff * (sa - ea)
        rb_new = rb + k_eff * ((1.0 - sa) - (1.0 - ea))
        ratings[fa] = ra_new
        ratings[fb] = rb_new
        peak[fa] = max(peak.get(fa, init_elo), ra_new)
        peak[fb] = max(peak.get(fb, init_elo), rb_new)

    side_a = pd.DataFrame({
        "fighter": fights["fighter_a"],
        "date": fights["date"],
        "weight_class": fights["weight_class"],
        "win": (fights["result_a"] == 1.0).astype(int),
        "loss": (fights["result_a"] == 0.0).astype(int),
        "draw": (fights["result_a"] == 0.5).astype(int),
        "finish_win": ((fights["result_a"] == 1.0) & fights["method"].isin(["KO/TKO", "SUB"])).astype(int),
    })
    side_b = pd.DataFrame({
        "fighter": fights["fighter_b"],
        "date": fights["date"],
        "weight_class": fights["weight_class"],
        "win": (fights["result_a"] == 0.0).astype(int),
        "loss": (fights["result_a"] == 1.0).astype(int),
        "draw": (fights["result_a"] == 0.5).astype(int),
        "finish_win": ((fights["result_a"] == 0.0) & fights["method"].isin(["KO/TKO", "SUB"])).astype(int),
    })
    long_df = pd.concat([side_a, side_b], ignore_index=True)

    stats = long_df.groupby("fighter", as_index=False).agg(
        wins=("win", "sum"),
        losses=("loss", "sum"),
        draws=("draw", "sum"),
        finish_wins=("finish_win", "sum"),
        first_fight_date=("date", "min"),
        last_fight_date=("date", "max"),
        primary_division=("weight_class", lambda s: s.mode().iloc[0] if len(s) else "Unknown"),
    )

    max_date = pd.to_datetime(fights["date"]).max()
    active_cutoff = (max_date - pd.Timedelta(days=730)).strftime("%Y-%m-%d")

    out = elo_df.merge(stats, on="fighter", how="left")
    out["peak_elo"] = out["fighter"].map(peak).astype("float64")
    out["is_active"] = out["last_fight_date"] >= active_cutoff
    out["rank_all_time"] = np.arange(1, len(out) + 1, dtype=np.int32)
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description="Ingest UFCStats fight ledger and compute MMA Elo.")
    parser.add_argument("--refresh", action="store_true", help="Re-download raw CSVs even if cached.")
    args = parser.parse_args()

    DATA_DIR.mkdir(parents=True, exist_ok=True)
    print("Fetching UFCStats mirror CSVs from GitHub...", flush=True)
    events_raw = fetch_csv(EVENT_CSV_URL, "ufc_event_details.csv", refresh=args.refresh)
    results_raw = fetch_csv(RESULTS_CSV_URL, "ufc_fight_results.csv", refresh=args.refresh)
    print(f"Downloaded {len(events_raw):,} events and {len(results_raw):,} raw fight rows.", flush=True)

    fights, n_nc = build_fights_table(events_raw, results_raw)
    fights_pq = DATA_DIR / "fights.parquet"
    fights.to_parquet(fights_pq, index=False, compression="zstd")
    print(
        f"Saved {len(fights):,} rated UFC bouts ({fights['date'].min()} to {fights['date'].max()}, "
        f"{n_nc} NC/unrated excluded) -> {fights_pq} ({fights_pq.stat().st_size / 1024:.1f} KB)",
        flush=True,
    )

    elo_base = calculate_mma_elo(fights)
    elo_full = enrich_elo_table(fights, elo_base)
    elo_pq = DATA_DIR / "elo_ratings.parquet"
    elo_full.to_parquet(elo_pq, index=False, compression="zstd")
    print(
        f"Saved {len(elo_full):,} rated UFC fighters -> {elo_pq} ({elo_pq.stat().st_size / 1024:.1f} KB)",
        flush=True,
    )

    print("\n=== Top 20 All-Time UFC Elo (Final Rating) ===")
    cols = ["rank_all_time", "fighter", "elo", "peak_elo", "fights", "wins", "losses", "draws", "primary_division", "last_fight_date"]
    print(elo_full[cols].head(20).to_string(index=False))

    print("\n=== Top 20 Active UFC Elo (Fought within 2 years) ===")
    active = elo_full[elo_full["is_active"]].reset_index(drop=True)
    active.insert(0, "rank_active", np.arange(1, len(active) + 1))
    print(active[["rank_active", "fighter", "elo", "peak_elo", "fights", "wins", "losses", "primary_division", "last_fight_date"]].head(20).to_string(index=False))

    print("\n=== Top 20 All-Time Peak UFC Elo ===")
    peak_top = elo_full.sort_values("peak_elo", ascending=False).reset_index(drop=True)
    peak_top.insert(0, "rank_peak", np.arange(1, len(peak_top) + 1))
    print(peak_top[["rank_peak", "fighter", "peak_elo", "elo", "fights", "wins", "losses", "primary_division", "last_fight_date"]].head(20).to_string(index=False))


if __name__ == "__main__":
    main()
