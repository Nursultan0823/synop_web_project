from pathlib import Path
import os

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://meteo_user:meteo_pass@localhost:5432/meteo1"
)

SYNOP_YEAR = int(os.getenv("SYNOP_YEAR", "2026"))
SYNOP_MONTH = int(os.getenv("SYNOP_MONTH", "4"))