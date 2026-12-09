import os
from dotenv import load_dotenv

load_dotenv()
LTA_API_KEY = os.getenv("LTA_API_KEY")
if not LTA_API_KEY:
    raise RuntimeError("LTA_API_KEY is not set")
