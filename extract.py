import requests
from config import LTA_API_KEY
import pandas as pd
import logging

logger = logging.getLogger(__name__)


def extract(busStopCode):
    url = "https://datamall2.mytransport.sg/ltaodataservice/v3/BusArrival"
    headers = {"AccountKey": LTA_API_KEY, "accept": "application/json"}
    params = {"BusStopCode": busStopCode}
    try:
        response = requests.get(url, params=params, headers=headers, timeout=30)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        logger.error("Extraction failed for stop %s: %s", busStopCode, e)
        raise
    return response.json()
