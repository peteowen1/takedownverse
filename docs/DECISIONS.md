# Decisions Log — takedownverse

- **D-01 (2026-12-15):** Created `takedownverse` (`takedown` R pkg + `takedown_py` Python pkg) using the hybrid single-repo pattern. Chose sport-universal `takedown` name (covers UFC, PRIDE, Bellator, ONE, PFL without UFC trademarks).
- **D-02 (2026-12-15):** Built finish-method multiplier (`KO/TKO` & `SUB` vs `DEC`) into `calculate_mma_elo()` across both R and Python implementations.
