# LTA Bus Arrival ETL Pipeline

A small ETL pipeline that pulls live bus arrival data from the LTA DataMall API,
flattens the nested JSON into a clean table, and loads it into PostgreSQL on a schedule.

It can be run in two ways:

1. **Script:** `main.py`, scheduled with cron.
2. **Apache Airflow:** the DAG in `dags/lta_bus_etl.py`, with one task per ETL stage.

## Architecture

```
LTA DataMall API -> extract.py -> transform.py -> load.py -> PostgreSQL
```

Both run modes use the same three modules.

**Script mode:** `main.py` loops over the stop codes and runs extract, transform and load for each stop.

**Airflow mode:** the DAG `lta_bus_etl` runs four tasks every 5 minutes:

```
extract_task -> transform_task -> load_task -> cleanup_task
```

Tasks pass **file paths** to each other, not data (Airflow stores each task's return value as an XCom, which should stay small):

```
extract_task    saves data/raw_<stop>_<timestamp>.json    one raw API response per stop
transform_task  saves data/clean_<stop>_<timestamp>.csv   one flattened table per stop
load_task       reads the CSV files and appends them to PostgreSQL
cleanup_task    deletes files in data/ older than 1 day
```

| File                  | Role                                                                                                  |
| --------------------- | ----------------------------------------------------------------------------------------------------- |
| `extract.py`          | Calls the API for one bus stop, returns the raw JSON as a dict                                        |
| `transform.py`        | Flattens nested JSON, unpivots NextBus/NextBus2/NextBus3 into one row per bus, fixes types, validates |
| `load.py`             | Renames columns and appends rows to the `bus_arrival` table                                           |
| `main.py`             | Script mode: configures logging, loops over stop codes, continues past failures                       |
| `dags/lta_bus_etl.py` | Airflow mode: the four-task DAG                                                                       |
| `config.py`           | Reads secrets and DB settings from `.env`; holds the list of stop codes (`STOP_CODES`)                |
| `tests/`              | pytest tests for `transform.py`                                                                       |

To change which bus stops are fetched, edit `STOP_CODES` in `config.py`. Both run modes use it.

## Setup

1. Clone the repo and create a virtual environment:
   ```bash
   python -m venv venv && source venv/bin/activate
   pip install -r requirements.txt
   ```
2. Get a free API key from LTA DataMall.
3. Copy the template and fill in your values:
   ```bash
   cp .env.example .env
   ```
4. Create a Postgres database and run the table definition:
   ```sql
   CREATE TABLE IF NOT EXISTS bus_arrival (
       bus_stop_code     VARCHAR(10) NOT NULL,
       service_no        VARCHAR(10) NOT NULL,
       operator          VARCHAR(10),
       bus_order         SMALLINT NOT NULL,
       origin_code       VARCHAR(10),
       destination_code  VARCHAR(10),
       estimated_arrival TIMESTAMPTZ NOT NULL,
       monitored         SMALLINT,
       latitude          DOUBLE PRECISION,
       longitude         DOUBLE PRECISION,
       visit_number      SMALLINT,
       load              VARCHAR(5),
       feature           VARCHAR(5),
       bus_type          VARCHAR(5),
       fetched_at        TIMESTAMPTZ NOT NULL,
       PRIMARY KEY (bus_stop_code, service_no, bus_order, fetched_at)
   );
   ```

## Running it

### Option A: script

```bash
python main.py
```

To schedule it every 5 minutes with cron:

```
*/5 * * * * cd /path/to/etl && /path/to/etl/venv/bin/python main.py >> cron.log 2>&1
```

### Option B: Airflow

Airflow goes in its own virtual environment, because its dependencies are large and strict. Install it with the official constraints file (version and Python version must match):

```bash
python -m venv .venv-airflow && source .venv-airflow/bin/activate
pip install "apache-airflow==3.4.1" \
  --constraint "https://raw.githubusercontent.com/apache/airflow/constraints-3.4.1/constraints-3.14.txt"
pip install requests pandas sqlalchemy "psycopg[binary]" python-dotenv
```

Start it from the project folder (do this in every new terminal):

```bash
source .venv-airflow/bin/activate
export AIRFLOW_HOME="$(pwd)/airflow_home"
export AIRFLOW__CORE__DAGS_FOLDER="$(pwd)/dags"
airflow standalone
```

Then open http://localhost:8080. The username is `admin` and the generated password is in `airflow_home/simple_auth_manager_passwords.json.generated`. Find the DAG `lta_bus_etl`, switch it on to run every 5 minutes, or press **Trigger** for a single run.

**Do not run cron and the Airflow schedule at the same time**, or every fetch is stored twice.

### Tests

```bash
python -m pytest -v
```

## How failures are handled (Airflow mode)

- **A stop fails** (for example a bad stop code, HTTP 500): it is skipped and the other stops continue. The `extract_task` log ends with a summary like `Succeeded: 2, failed: ['abc']`.
- **Every stop fails:** `extract_task` raises an error, so the run turns red instead of looking successful with no data.
- **A stop has no buses** (for example late at night): the API answers normally with an empty list. `transform_task` skips it and writes no CSV.
- **Old files:** `cleanup_task` removes raw and clean files older than 1 day. The rows themselves stay in PostgreSQL.

## Design decisions

- **Wide to long:** the API returns three column groups per service. They are unpivoted into one row per upcoming bus with a `bus_order` column, so the table has no repeated column groups.
- **IDs stored as text:** `ServiceNo` can be `12e` or `NR1`, and stop codes can have leading zeros. The CSV files are read back with explicit types so these are not turned into numbers.
- **`NULL` instead of `0.0`:** untracked buses (`Monitored = 0`) report no usable coordinates, so they are stored as `NULL`.
- **Missing buses dropped:** empty `NextBus2/3` entries are removed instead of being stored as blank rows.
- **History is appended:** `fetched_at` is part of the primary key, so each fetch is kept as a separate observation.
- **Files between tasks:** raw JSON is saved as the API sent it, and the cleaned table is saved as CSV. Passing paths keeps XCom small, and the files are easy to open when debugging.

## Known limitations

- Neither cron nor Airflow runs while the laptop is asleep, so the history has gaps.
- `airflow standalone` uses a local SQLite database, which is fine for development but not for production.
- No automatic retries on API failures.
- Loading is not idempotent: loading the same CSV twice fails with a duplicate key error, because the rows already exist.
- If one CSV fails to load, the remaining stops in that run are not loaded.
- Single table, no raw layer in the database (raw JSON files are kept for 1 day only).

## Run with Docker

Requires Docker Desktop.

1. Create your settings file and add your LTA DataMall key:
   ```bash
   cp .env.docker.example .env.docker
   ```
2. Start the database. The `bus_arrival` table is created automatically
   from `schema.sql` the first time:
   ```bash
   docker compose up -d db
   ```
3. Run the pipeline once:
   ```bash
   docker compose run --rm etl
   ```
4. Check the rows:
   ```bash
   docker compose exec db psql -U postgres -d sg_etl -c "SELECT count(*) FROM bus_arrival;"
   ```
5. Stop everything (data is kept in a volume):
   ```bash
   docker compose down
   ```

Notes: the database is exposed on port 5433 on the host. Use `docker compose down -v`
only if you want to delete the data and re-run `schema.sql`.
