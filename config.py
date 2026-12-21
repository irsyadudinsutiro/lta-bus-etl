import os
from dotenv import load_dotenv

load_dotenv()
REQUIRED_ENV_VARS = [
    "LTA_API_KEY",
    "DB_HOST",
    "DB_PORT",
    "DB_NAME",
    "DB_USER",
    "DB_PASSWORD",
]

for var in REQUIRED_ENV_VARS:
    if not os.getenv(var):
        raise RuntimeError(f"{var} is not set")

LTA_API_KEY = os.getenv("LTA_API_KEY")
DB_HOST = os.getenv("DB_HOST")
DB_PORT = os.getenv("DB_PORT")
DB_NAME = os.getenv("DB_NAME")
DB_USER = os.getenv("DB_USER")
DB_PASSWORD = os.getenv("DB_PASSWORD")

STOP_CODES = ["59149", "59159", "59091"]
