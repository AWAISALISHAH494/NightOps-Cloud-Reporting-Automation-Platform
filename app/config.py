import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

INPUT_FILE = Path(
    os.getenv(
        "INPUT_FILE",
        BASE_DIR / "data/input/transactions.csv"
    )
)

REPORT_DIR = Path(
    os.getenv(
        "REPORT_DIR",
        BASE_DIR / "reports/daily"
    )
)

LOG_DIR = Path(
    os.getenv(
        "LOG_DIR",
        BASE_DIR / "logs"
    )
)

REPORT_DIR.mkdir(parents=True, exist_ok=True)
LOG_DIR.mkdir(parents=True, exist_ok=True)