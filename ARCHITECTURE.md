# Architecture — takedownverse

```
C:\dev\sports-forensics (Study 21: RTX 5070 Turbo MMA Pose + gemini-decision-2)
        │  scripts/sync_from_forensics.py
        ▼
takedowndata/  (Zstd Parquet: cv_bouts.parquet, cv_segments.parquet, fighter_ratings.parquet)
        ├──► GitHub Releases (peteowen1/takedownverse)  ──► R `takedown::load_*()` via piggyback + arrow
        └──► Google Drive 30 TB Lake (fptpost@gmail.com) ──► Archival frame Parquet + 6-frame thumbs
```

## Core Tables
1. `cv_bouts.parquet`: Fight-level 32-year MMA biomechanics (`pct_ground_fight`, `pct_clinch_cage`, `pct_standing_strike`, `level_changes_per_rd`, `both_stance_width`, `both_hands_down_pct`, `gd_primary_combat_domain`, `gd_striking_stance_style`).
2. `cv_segments.parquet`: 5-minute round-level time series tracking cardio/grappling shift from R1 to R5.
3. `fights.parquet` *(next)*: Full UFC/PRIDE/Bellator fight history feeding multi-skill Elo (striking vs grappling / KO vs Sub vs Dec).
