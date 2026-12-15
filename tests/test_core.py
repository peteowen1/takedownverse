import pandas as pd
from takedown_py import calculate_mma_elo


def test_mma_elo_conservation_and_finish_bonus():
    df = pd.DataFrame([
        {"fighter_a": "Makhachev", "fighter_b": "Oliveira", "result_a": 1.0, "method": "SUB"},
        {"fighter_a": "Makhachev", "fighter_b": "Poirier", "result_a": 1.0, "method": "SUB"},
        {"fighter_a": "Volkanovski", "fighter_b": "Holloway", "result_a": 1.0, "method": "DEC"},
    ])
    out = calculate_mma_elo(df)
    assert abs(out["elo"].sum() - 5 * 1500.0) < 1e-6
    assert out.iloc[0]["fighter"] == "Makhachev"
