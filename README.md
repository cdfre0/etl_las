# LFB Data Warehouse

A dimensional (Kimball) warehouse on London Fire Brigade open data, with a dashboard that answers
12 questions about response times, demand and station workload.

**Stack:** Python loader, Snowflake, dbt Core, Streamlit, and Airflow in Docker to run it all.

| Document | Content |
|---|---|
| [`docs/SPEC.md`](docs/SPEC.md) | Requirements and definitions |
| [`docs/TASKS.md`](docs/TASKS.md) | Work plan |
| [`docs/data_profile.md`](docs/data_profile.md) | Facts about the source files |
| [`docs/star_model.md`](docs/star_model.md) | Tables, diagram and bus matrix |
| [`docs/FINDINGS.md`](docs/FINDINGS.md) | **Answers to the 12 questions** |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Choices and reasons, in plain language |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | What was done, with test results |
| [`docs/BLOCKED.md`](docs/BLOCKED.md) | Open points for the owner |

## How it works

```
source files -> raw -> staging -> curated -> marts -> dashboard
```

| Step | What happens | Code |
|---|---|---|
| Load | Copies the files into `raw`, every column as text | `scripts/load_raw.py` |
| Staging | Renames columns and converts text to dates and numbers | `dbt/models/staging` |
| Curated | Removes duplicates, fixes and flags data problems | `dbt/models/curated` |
| Marts | Star schema, and one or more result tables per question | `dbt/models/marts` |
| Dashboard | Shows the result tables | `app/streamlit_app.py` |

The problems found in the source data, and how each is handled, are listed in
[`docs/data_profile.md`](docs/data_profile.md), section 7.

## Setup

Do this once. On Windows, run all commands in **Git Bash**, not PowerShell.

You need:
- [uv](https://docs.astral.sh/uv/)
- a Snowflake account where you can use the role `ACCOUNTADMIN` (a trial account works)
- [Docker Desktop](https://www.docker.com/products/docker-desktop/), only to run the pipeline with Airflow

### 1. Install the Python packages

uv downloads Python 3.12 if it is missing.

```bash
uv sync --locked
```

### 2. Create a key pair

The scripts log in with a key instead of a password. Keep it outside the repo.

```bash
mkdir -p ~/.snowflake
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowflake/lfb_key.p8 -nocrypt
openssl rsa -in ~/.snowflake/lfb_key.p8 -pubout -out ~/.snowflake/lfb_key.pub
chmod 600 ~/.snowflake/lfb_key.p8
```

### 3. Prepare Snowflake

Open [`scripts/setup_snowflake.sql`](scripts/setup_snowflake.sql), fill in the two placeholders, and run it in Snowsight
with the role `ACCOUNTADMIN`. It creates the role, warehouse, database, login user and a limit of 20 credits per month.

### 4. Set the connection

```bash
cp .env.example .env
```

Fill in `.env`:
- `SNOWFLAKE_ACCOUNT`: run `select current_organization_name() || '-' || current_account_name()` in Snowsight.
- `SNOWFLAKE_USER`: `lfb_service`, unless you changed it in step 3.
- `SNOWFLAKE_PRIVATE_KEY_PATH`: the full path to `lfb_key.p8`. `~` does not work here. On Windows use forward slashes,
  for example `C:/Users/you/.snowflake/lfb_key.p8`.

Then check it. The last line should say `All checks passed!`.

```bash
scripts/dbt.sh debug
```

### 5. Add the source files

The files are not in git. Names and folders must match exactly.

| Files in `data/raw/` | Where to get them |
|---|---|
| `incidents/LFB Incident data from 2009 - 2017.csv`<br>`incidents/LFB Incident data from 2018 - 2023.xlsx`<br>`incidents/LFB Incident data from 2024 onwards.xlsx` | Project SharePoint folder. Original: [LFB incident records](https://data.london.gov.uk/dataset/london-fire-brigade-incident-records-em8xy) |
| `mobilisations/LFB Mobilisation data from January 2009 - 2014.xlsx`<br>`mobilisations/LFB Mobilisation data from 2015 - 2020.xlsx`<br>`mobilisations/LFB Mobilisation data from 2021 - 2024.csv`<br>`mobilisations/LFB Mobilisation data from 2025.csv` | Project SharePoint folder. Original: [LFB mobilisation records](https://data.london.gov.uk/dataset/london-fire-brigade-mobilisation-records-24r65) |
| `census2021/<table>/census2021-<table>-ltla.csv`, for `ts001`, `ts011`, `ts045` and `ts054`<br>`imd2025/File_10_IoD2025_LAD_Summaries_lower-tier_v2.xlsx` | `uv run scripts/download_sources.py` downloads these |
| `borough_profiles/london-borough-profiles_unofficial-copy.csv` | No download link is known. Ask the team for the file |

**Use the SharePoint copies of the LFB files.** LFB updates the newest files regularly. The tests expect the exact
row counts of our copies, which run to 2026-09-30, so they fail with a newer download.

## Run with Airflow

Airflow runs every step in order and stops at the first error. The tables stay in Snowflake; only Airflow runs on
your computer. Give Docker at least 6 GB of memory.

```bash
docker compose up -d --build
```

1. Open http://localhost:8080 and log in with `admin` / `admin`.
2. Open `lfb_pipeline` and click **Trigger DAG** (the play button).
3. Wait until all six steps are green. If one turns red, click it and open **Logs**.

| Step | What it does |
|---|---|
| `load_raw` | Loads all files into `raw` |
| `build_staging`, `build_curated`, `build_marts` | Build one layer each, then test it |
| `generate_docs` | Creates the table documentation, shown on http://localhost:8081 |
| `deploy_dashboard` | Puts the dashboard in Snowflake |

You can run it again at any time: tables are replaced, never added to. To repeat only part of it, click a step and
choose **Clear**. That step and the ones after it run again.

`docker compose down` stops Airflow. Your tables in Snowflake are not affected.

**If something goes wrong**
- `fill in .env first`: a value is missing in `.env`.
- `airflow-init` exits with an error: run `docker compose logs airflow-init`. Usually `SNOWFLAKE_PRIVATE_KEY_PATH` is wrong.
- A port is already in use: set `AIRFLOW_PORT` or `DBT_DOCS_PORT` in `.env`.
- Linux only: if the key cannot be read, set `AIRFLOW_UID` in `.env` to the output of `id -u`.

## Run by hand

The same steps without Docker:

| Step | Command |
|---|---|
| 1. Load the files into `raw` | `uv run --env-file .env scripts/load_raw.py` |
| 2. Build and test all tables | `scripts/dbt.sh build` |
| 3. Open the dashboard locally | `uv run --env-file .env streamlit run app/streamlit_app.py` |
| 4. Deploy it to Snowflake | `uv run --env-file .env scripts/deploy_app.py` |

## Open the dashboard

In Snowflake, open **Projects > Streamlit > London Fire Brigade** with the role `lfb_role`.

## Checks

`scripts/verify.sh <phase>` runs every check up to that phase and exits non-zero on any failure. Phase 0 is the setup,
1 the raw data, 2 the star schema, 3 the questions and 4 the dashboard. `scripts/verify.sh 4` checks everything.

It also checks that the spec and the tests are unchanged since a person approved them. That version is marked with the
git tag `phase0-approved`. If your copy does not have the tag, get it with `git fetch --tags`. If it was never pushed,
a person reviews the protected files at commit `b6f7015` and creates it:

```bash
git tag phase0-approved b6f7015
git push origin phase0-approved
```

## Claude Code on Windows

The safety hook in `.claude/` runs `python3`, which Windows usually does not have. Claude Code then blocks every edit and
command. See [`docs/BLOCKED.md`](docs/BLOCKED.md) for the fix, which a person has to make.
