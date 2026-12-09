import logging
from extract import extract
from transform import transform

logger = logging.getLogger(__name__)

if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )
    logger.info("Pipeline started")
    data = extract("59141")
    long_df = transform(data)
    logger.info("Transformed %s rows", len(long_df))
