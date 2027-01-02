# LFB Data Warehouse

A dimensional (Kimball) warehouse on London Fire Brigade open data, with a dashboard that answers
12 questions about response times, demand and station workload.

**Stack:** Python loader, Snowflake, dbt Core, Streamlit.

| Document | Content |
|---|---|
| [`docs/SPEC.md`](docs/SPEC.md) | Requirements and definitions |
| [`docs/TASKS.md`](docs/TASKS.md) | Work plan |
| [`docs/data_profile.md`](docs/data_profile.md) | Facts about the source files |
| [`docs/star_model.md`](docs/star_model.md) | Tables, diagram and bus matrix |
| [`docs/semantic_layer.md`](docs/semantic_layer.md) | What the data means and how each metric is calculated |
| [`docs/TODO.md`](docs/TODO.md) | What is still missing |
| [`docs/FINDINGS.md`](docs/FINDINGS.md) | **Answers to the 12 questions** |
| [`docs/DECISIONS.md`](docs/DECISIONS.md) | Choices and reasons, in plain language |
| [`docs/PROGRESS.md`](docs/PROGRESS.md) | What was done, with test results |
| [`docs/BLOCKED.md`](docs/BLOCKED.md) | Open points for the owner |

## Setup

You need [uv](https://docs.astral.sh/uv/) and a Snowflake account with the role `lfb_role`,
warehouse `lfb_wh`, database `lfb_dev` and an empty schema `lfb_dev.raw`. The role needs all privileges
on that schema, and `create schema` on the database.

1. **Install.** uv downloads Python 3.12 if it is missing.

   ```bash
   uv sync --locked
   ```

2. **Create a key pair** outside the repo, if you do not have one.

   ```bash
   mkdir -p ~/.snowflake
   openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.snowflake/lfb_key.p8 -nocrypt
   openssl rsa -in ~/.snowflake/lfb_key.p8 -pubout -out ~/.snowflake/lfb_key.pub
   chmod 600 ~/.snowflake/lfb_key.p8
   ```

   Register the public key on your user in Snowsight. Paste the text between the header and footer lines:

   ```sql
   alter user <your_user> set rsa_public_key = '<public key>';
   ```

3. **Set the connection.** Copy the template and fill in the three values.

   ```bash
   cp .env.example .env
   ```

4. **Add the source files** under `data/raw/`. Exact names are in
   [`docs/data_profile.md`](docs/data_profile.md) and SPEC section 2.

5. **Check the connection.**

   ```bash
   uv run --env-file .env dbt debug --project-dir dbt --profiles-dir dbt
   ```

## Run

| Step | Command |
|---|---|
| 1. Load the files into `raw` | `uv run --env-file .env scripts/load_raw.py` |
| 2. Build and test all tables | `scripts/dbt.sh build` |
| 3. Open the dashboard locally | `uv run --env-file .env streamlit run app/streamlit_app.py` |
| 4. Deploy it to Snowflake | `uv run --env-file .env scripts/deploy_app.py` |

In Snowflake, open **Projects > Streamlit > London Fire Brigade** with the role `lfb_role`.

## Checks

`scripts/verify.sh <phase>` runs every check up to that phase (0 to 4) and exits non-zero on any failure.
