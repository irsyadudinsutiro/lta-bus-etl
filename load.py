import logging
from sqlalchemy import create_engine
from sqlalchemy import URL
from config import DB_HOST, DB_NAME, DB_PASSWORD, DB_PORT, DB_USER

logger = logging.getLogger(__name__)


COLUMN_MAP = {
    "BusStopCode": "bus_stop_code",
    "ServiceNo": "service_no",
    "Operator": "operator",
    "bus_order": "bus_order",
    "OriginCode": "origin_code",
    "DestinationCode": "destination_code",
    "EstimatedArrival": "estimated_arrival",
    "Monitored": "monitored",
    "Latitude": "latitude",
    "Longitude": "longitude",
    "VisitNumber": "visit_number",
    "Load": "load",
    "Feature": "feature",
    "Type": "bus_type",
    "FetchedAt": "fetched_at",
}


def get_engine():
    url = URL.create(
        "postgresql+psycopg",
        username=DB_USER,
        password=DB_PASSWORD,
        host=DB_HOST,
        port=DB_PORT,
        database=DB_NAME,
    )
    return create_engine(url=url)


def load(df, engine):
    if df.empty:
        logger.warning("Nothing to add, DataFrame is empty")
        return 0

    bulk = df.rename(columns=COLUMN_MAP)[list(COLUMN_MAP.values())]

    try:
        bulk.to_sql("bus_arrival", con=engine, if_exists="append", index=False)
    except Exception as e:
        logger.error("Load failed: %s", e)
        raise

    logger.info("Loaded %s rows into bus_arrival", len(bulk))
    return len(bulk)
