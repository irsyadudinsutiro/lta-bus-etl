import pandas as pd
import logging

logger = logging.getLogger(__name__)


def transform(response):
    if not response.get("Services"):
        logger.warning("No services returned for stop %s", response.get("BusStopCode"))
        return pd.DataFrame()

    df = pd.json_normalize(response, record_path=["Services"], meta=["BusStopCode"])

    ## Pivoting from Wide to Long format manually
    frames = []
    for order, prefix in enumerate(["NextBus", "NextBus2", "NextBus3"], start=1):
        sub = df.filter(like=prefix + ".")
        part = df[["BusStopCode", "ServiceNo", "Operator"]].copy()
        sub.columns = [c.split(".")[1] for c in sub.columns]
        part = pd.concat([part, sub], axis=1)
        part["bus_order"] = order
        frames.append(part)
    long_df = pd.concat(frames, ignore_index=True)

    ## Converting multiple columns to appropriate datatypes
    long_df["EstimatedArrival"] = pd.to_datetime(
        long_df["EstimatedArrival"], errors="coerce"
    )
    long_df["Latitude"] = pd.to_numeric(long_df["Latitude"], errors="coerce")
    long_df["Longitude"] = pd.to_numeric(long_df["Longitude"], errors="coerce")
    long_df["VisitNumber"] = pd.to_numeric(
        long_df["VisitNumber"], errors="coerce"
    ).astype("Int64")
    long_df["Monitored"] = pd.to_numeric(long_df["Monitored"], errors="coerce").astype(
        "Int64"
    )

    long_df = long_df.dropna(subset=["EstimatedArrival"]).copy()
    long_df["FetchedAt"] = pd.Timestamp.now(tz="Asia/Singapore")

    ## Transforming geospatial values for rows with monitored equals to 0
    untracked = long_df["Monitored"] == 0
    long_df.loc[untracked, ["Latitude", "Longitude"]] = None
    ## Accounting for potential empty-string values
    text_cols = ["Load", "Type", "Feature"]
    long_df[text_cols] = long_df[text_cols].replace("", None)

    ## Checking if null values in Lat and Long align with Monitored equals to 0
    untrackedMon = (long_df["Monitored"] == 0).astype(bool)
    missing_lat = long_df["Latitude"].isnull()
    if (untrackedMon == missing_lat).all():
        logger.info("Check passed: every missing coordinate matches Monitored == 0")
    else:
        mismatch = long_df[untrackedMon != missing_lat]
        logger.warning(
            "Check failed: %s rows have missing coordinates not explained by Monitored",
            len(mismatch),
        )

    return long_df
