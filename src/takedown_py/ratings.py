"""Sequential MMA Elo with finish-method multiplier (mirrors R takedown::calculate_mma_elo)."""
from __future__ import annotations

import pandas as pd


def calculate_mma_elo(
    fights: pd.DataFrame,
    k: float = 36.0,
    finish_mult: float = 1.25,
    init_elo: float = 1500.0,
) -> pd.DataFrame:
    ratings: dict[str, float] = {}
    counts: dict[str, int] = {}
    has_method = "method" in fights.columns
    for row in fights.itertuples(index=False):
        fa, fb, sa = str(row.fighter_a), str(row.fighter_b), float(row.result_a)
        ra = ratings.get(fa, init_elo)
        rb = ratings.get(fb, init_elo)
        ea = 1.0 / (1.0 + 10.0 ** ((rb - ra) / 400.0))
        meth = str(getattr(row, "method", "")).upper() if has_method else ""
        is_fin = ("KO" in meth or "SUB" in meth) and sa != 0.5
        k_eff = k * finish_mult if is_fin else k
        ratings[fa] = ra + k_eff * (sa - ea)
        ratings[fb] = rb + k_eff * ((1.0 - sa) - (1.0 - ea))
        counts[fa] = counts.get(fa, 0) + 1
        counts[fb] = counts.get(fb, 0) + 1
    out = pd.DataFrame([{"fighter": f, "elo": r, "fights": counts[f]} for f, r in ratings.items()])
    return out.sort_values("elo", ascending=False).reset_index(drop=True)
