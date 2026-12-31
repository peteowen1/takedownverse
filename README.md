# takedownverse <img src="man/figures/logo.png" align="right" height="139" alt="takedown hex logo" />

MMA / UFC / PRIDE analytics, fighter ratings (with KO/TKO & Submission finish weighting), and **32-year broadcast computer-vision biomechanics** (`1993–2025`: UFC 1 NHB/BJJ → PRIDE → Modern Championship MMA).

Built as a **hybrid single-repo** combining:
- **`takedown/` (R package):** Clean `piggyback` + `arrow` Parquet loaders (`load_cv_bouts()`, `load_cv_segments()`, `load_fighter_cv_profiles()`), finish-weighted MMA Elo ratings (`calculate_mma_elo()`), and style-matchup helpers.
- **`src/takedown_py/` + `scripts/` (Python):** Local RTX 5070 GPU pose ingestion (`pct_ground_fight`, `pct_clinch_cage`, `pct_standing_strike`, `level_changes_per_rd`, `both_stance_width`), `gemini-decision-1` multimodal combat-domain tagging, and GitHub Release publishing.
- **`takedowndata/`:** Local Parquet lake (gitignored; synced via GitHub Releases & Google Drive `fptpost@gmail.com`).

## Quick Start

### R (`takedown`)
```r
devtools::install("C:/dev/takedownverse/takedown")
library(takedown)

bouts <- load_cv_bouts()
elo <- calculate_mma_elo(fights_df)
```

### Python (`takedown_py`)
```powershell
pip install -e C:\dev\takedownverse --no-deps
python C:\dev\takedownverse\scripts\sync_from_forensics.py
pytest C:\dev\takedownverse\tests -q
```
