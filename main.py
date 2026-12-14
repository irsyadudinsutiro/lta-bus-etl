import time
import logging
from extract import extract
from transform import transform
from load import load, get_engine

logger = logging.getLogger(__name__)

STOPCODES = ["59149", "59159", "59091"]

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger.info("Pipeline started")
    engine = get_engine()
    ok, failed = 0, []
    for code in STOPCODES:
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
