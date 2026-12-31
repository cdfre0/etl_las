# Decisions

Choices the spec left open, with the reason. Newest first.

## 2026-12-31: Phase 0

- **Acceptance tests are Python, not dbt tests.** They query Snowflake directly, so the dbt code being
  tested cannot influence them. dbt has its own tests as well.
- **Expected numbers were recomputed from the source files**, not copied from `data_profile.md`.
  They all match, with one clarification: 552 mobilisations happened on 2023-12-31, of which 550 have no
  incident. The other two belong to one incident dated 2023-12-30 (pumps sent just after midnight).
- **Borough figures** use a 0-100 scale for percentages. Each percentage uses the household total of its own
  Census table. `households` comes from TS054.
- **Names fixed by the tests:** raw tables `census_ts001`, `census_ts011`, `census_ts045`, `census_ts054`,
  `imd_2025`, `borough_profiles`; one result per question named `marts.rpt_qNN_<name>`.
- **The approval tag `phase0-approved`** marks the version of the protected files a human reviewed.
  `scripts/verify.sh` fails if they differ from it.
