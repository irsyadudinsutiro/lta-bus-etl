import json
import sys
from datetime import datetime
from pathlib import Path

from airflow.sdk import dag, task, get_current_context

ETL_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ETL_DIR))

DATA_DIR = ETL_DIR / "data"


@dag(
    schedule="*/5 * * * *",
    start_date=datetime(2026, 12, 1),
    catchup=False,
)
def lta_bus_etl():

    @task
    def extract_task():
        from extract import extract
        from config import STOP_CODES

        DATA_DIR.mkdir(exist_ok=True)
        ts = get_current_context()["ts_nodash"]

        paths = []
        failed = []
        for stop in STOP_CODES:
            try:
                data = extract(stop)
                path = DATA_DIR / f"raw_{stop}_{ts}.json"
                path.write_text(json.dumps(data))
                paths.append(str(path))
            except Exception:
                failed.append(stop)

        print(f"Succeeded: {len(paths)}, failed: {failed}")
        if not paths:
            raise RuntimeError("All stops failed")
        return paths

    @task
    def transform_task(raw_paths):
        from transform import transform

        clean_paths = []
        for raw_path in raw_paths:
            raw_file = Path(raw_path)
            raw = json.loads(raw_file.read_text())
            df = transform(raw)
            if df.empty:
                print(f"No buses for {raw_file.name}, skipping")
                continue
            clean_name = raw_file.name.replace("raw_", "clean_")
            clean_file = raw_file.with_name(clean_name).with_suffix(".csv")
            df.to_csv(clean_file, index=False)
            clean_paths.append(str(clean_file))
        return clean_paths

    @task
    def load_task(clean_paths):
        import pandas as pd
        from load import load, get_engine

        engine = get_engine()
        try:
            for clean_path in clean_paths:
                df = pd.read_csv(
                    clean_path,
                    dtype={
                        "BusStopCode": str,
                        "ServiceNo": str,
                        "OriginCode": str,
                        "DestinationCode": str,
                    },
                    parse_dates=["EstimatedArrival", "FetchedAt"],
                )
                df["Monitored"] = df["Monitored"].astype("Int64")
                df["VisitNumber"] = df["VisitNumber"].astype("Int64")
                load(df, engine)
        finally:
            engine.dispose()

    @task
    def cleanup_task():
        import time

        days_to_keep = 1
        cutoff = time.time() - days_to_keep * 24 * 60 * 60

        files = [f for f in DATA_DIR.glob("*") if f.is_file()]
        print(f"Looking in {DATA_DIR}")
        print(f"Found {len(files)} files, keeping the last {days_to_keep} day(s)")

        removed = 0
        for f in files:
            if f.stat().st_mtime < cutoff:
                f.unlink()
                removed += 1
        print(f"Removed {removed} old files")

    raw = extract_task()
    clean = transform_task(raw)
    load_task(clean) >> cleanup_task()


lta_bus_etl()
