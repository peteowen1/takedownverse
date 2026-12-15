# CLAUDE.md — takedownverse

MMA/UFC/PRIDE fighter ratings, method-of-victory modeling, and 32-year broadcast video biomechanics (`takedown` R package + `takedown_py` Python pipeline).
Read `docs/HOME.md` first; `docs/NEXT-STEPS.md` is the queue and `docs/DECISIONS.md` the engineering log.

## Shape of the Repo
- **Hybrid single git repo.** `takedown/` is an installable R package; `src/takedown_py/` + `scripts/` is the Python CV/modeling stack; `takedowndata/` is a plain working directory.
- **Branch discipline:** Always commit on `dev`; merge to `main` via PR.
- **No data/models/videos in git:** Parquet lakes, DuckDB databases, and raw video stay gitignored and publish via GitHub Releases (`piggyback`) and Google Drive (`fptpost@gmail.com`).
- **Upstream CV lab:** Syncs directly from `C:\dev\sports-forensics\studies\21-mma-32yr-evolution\data\` via `scripts/sync_from_forensics.py`.
