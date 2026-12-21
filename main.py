import time
import logging
from extract import extract
from transform import transform
from load import load, get_engine
from config import STOP_CODES

logger = logging.getLogger(__name__)


def run(stop_codes=STOP_CODES):
    engine = get_engine()
    ok, failed = 0, []
    for code in stop_codes:  # use the parameter
        time.sleep(0.5)
        try:
            data = extract(code)
            long_df = transform(data)
            load(long_df, engine)
            ok += 1
        except Exception as e:
            logger.error("Stop %s failed: %s", code, e)
            failed.append(code)
            continue

    engine.dispose()
    logger.info("Done: %s succeeded, %s failed %s", ok, len(failed), failed)
    return {"ok": ok, "failed": failed}  # the DAG reads this


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger.info("Pipeline started")
    run()
