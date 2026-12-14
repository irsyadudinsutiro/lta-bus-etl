import time
import logging
from extract import extract
from transform import transform
from load import load

logger = logging.getLogger(__name__)

StopCodes = ["59149", "59159", "59091"]

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger.info("Pipeline started")
    ok, failed = 0, []
    for code in StopCodes:
        time.sleep(0.5)
        try:
            data = extract(code)
            long_df = transform(data)
            load(long_df)
            ok += 1

        except Exception as e:
            logger.error("Stop %s failed: %s", code, e)
            failed.append(code)
            continue

    logger.info("Done: %s succeeded, %s failed %s", ok, len(failed), failed)
