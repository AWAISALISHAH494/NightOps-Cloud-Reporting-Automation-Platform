import csv
from pathlib import Path


REQUIRED_COLUMNS = {
    "transaction_id",
    "order_date",
    "customer_id",
    "product",
    "quantity",
    "unit_price",
    "status",
}


def load_transactions(file_path: Path) -> list[dict]:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Input file not found: {file_path}"
        )

    with file_path.open(
        mode="r",
        encoding="utf-8",
        newline=""
    ) as file:

        reader = csv.DictReader(file)

        if not reader.fieldnames:
            raise ValueError("CSV file is empty")

        missing = REQUIRED_COLUMNS - set(reader.fieldnames)

        if missing:
            raise ValueError(
                f"Missing CSV columns: {sorted(missing)}"
            )

        return list(reader)