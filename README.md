# LTA Bus Arrival ETL Pipeline

A small ETL pipeline that pulls live bus arrival data from the LTA DataMall API,
flattens the nested JSON into a clean table, and loads it into PostgreSQL on a schedule.

## Architecture

```
LTA DataMall API -> extract.py -> transform.py -> load.py -> PostgreSQL
                        ^ main.py orchestrates, cron schedules
```

| File           | Role                                                                                                  |
| -------------- | ----------------------------------------------------------------------------------------------------- |
| `extract.py`   | Calls the API for one bus stop provided by main.py, returns the raw JSON as a dict                    |
| `transform.py` | Flattens nested JSON, unpivots NextBus/NextBus2/NextBus3 into one row per bus, fixes types, validates |
| `load.py`      | Renames columns and appends rows to the `bus_arrival` table                                           |
| `main.py`      | Configures logging, loops over stop codes, continues past failures                                    |
| `config.py`    | Reads secrets and DB settings from `.env`                                                             |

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
   bus_stop_code VARCHAR(10) NOT NULL,
   service_no VARCHAR(10) NOT NULL,
   operator VARCHAR(10),
   bus_order SMALLINT NOT NULL,
   origin_code VARCHAR(10),
   destination_code VARCHAR(10),
   estimated_arrival TIMESTAMPTZ NOT NULL,
   monitored SMALLINT,
   latitude DOUBLE PRECISION,
   longitude DOUBLE PRECISION,
   visit_number SMALLINT,
   load VARCHAR(5),
   feature VARCHAR(5),
   bus_type VARCHAR(5),
   fetched_at TIMESTAMPTZ NOT NULL,
   PRIMARY KEY (bus_stop_code, service_no, bus_order, fetched_at)
   )
   ```
5. Run the pipeline:
   ```bash
   python main.py
   ```

## Scheduling

Runs every 5 minutes via cron:

```
*/5 * * * * cd /path/to/etl && /path/to/etl/venv/bin/python main.py >> cron.log 2>&1
```

## Design decisions

- **Wide to long:** the API returns three column groups per service. They are unpivoted into one row per upcoming bus with a `bus_order` column, so the table has no repeated column groups.
- **IDs stored as text:** `ServiceNo` can be `12e` or `NR1`, and stop codes can have leading zeros.
- **`NULL` instead of `0.0`:** untracked buses (`Monitored = 0`) report coordinates, which are stored as `NULL`.
- **Missing buses dropped:** empty `NextBus2/3` entries are removed, not stored as blank rows to prevent populating unnecessary entries.
- **History is appended:** `fetched_at` is part of the primary key, so each fetch helps to distinguish observations at two timestamps.
- **Failures are isolated:** one failing stop is logged and skipped, and the run reports a summary.

## Known limitations

- cron does not run while the Mac is asleep, so the history has gaps.
- No retries on API failures.
- Single table, no raw layer.

## Possible next steps

Airflow for orchestration, a raw JSON layer, data quality reporting.
