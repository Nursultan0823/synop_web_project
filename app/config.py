from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"

DATABASE_URL = os.getenv(
    "DATABASE_URL",
    "postgresql+psycopg2://meteo_user:meteo_pass@localhost:5432/meteo1"
)

SYNOP_YEAR = int(os.getenv("SYNOP_YEAR", "2026"))
SYNOP_MONTH = int(os.getenv("SYNOP_MONTH", "4"))

# Папка, в которую поступают файлы с данными. Каждый файл после обработки удаляется.
WATCH_DIR = Path(os.getenv("WATCH_DIR", str(BASE_DIR.parent / "test_ftp_data")))
# Как часто проверять папку, секунд
WATCH_INTERVAL = float(os.getenv("WATCH_INTERVAL", "10"))
# Файл берётся в работу, только если не менялся столько секунд (защита от недописанных файлов)
WATCH_MIN_FILE_AGE = float(os.getenv("WATCH_MIN_FILE_AGE", "5"))
# Какие файлы обрабатывать, через запятую. Пустое значение — все файлы.
WATCH_EXTENSIONS = tuple(
    ext.strip() for ext in os.getenv("WATCH_EXTENSIONS", ".txt").split(",") if ext.strip()
)
