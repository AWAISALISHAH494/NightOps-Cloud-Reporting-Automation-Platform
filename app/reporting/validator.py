from datetime import date


VALID_STATUSES = {
    "completed",
    "cancelled",
    "refunded",
}


def validate_transactions(
    transactions: list[dict]
) -> list[dict]:

    valid_records = []
    errors = []

    seen_ids = set()

    for row_number, transaction in enumerate(
        transactions,
        start=2
    ):

        try:
            transaction_id = transaction["transaction_id"].strip()

            if not transaction_id:
                raise ValueError("Missing transaction ID")

            if transaction_id in seen_ids:
                raise ValueError("Duplicate transaction ID")

            order_date = date.fromisoformat(
                transaction["order_date"]
            )

            customer_id = transaction["customer_id"].strip()
            product = transaction["product"].strip()

            quantity = int(transaction["quantity"])
            unit_price = float(transaction["unit_price"])

            status = transaction["status"].strip().lower()

            if not customer_id or not product:
                raise ValueError("Missing customer or product")

            if quantity <= 0:
                raise ValueError("Quantity must be positive")

            if unit_price < 0:
                raise ValueError("Unit price cannot be negative")

            if status not in VALID_STATUSES:
                raise ValueError(f"Invalid status: {status}")

            seen_ids.add(transaction_id)

            valid_records.append({
                "transaction_id": transaction_id,
                "order_date": order_date.isoformat(),
                "customer_id": customer_id,
                "product": product,
                "quantity": quantity,
                "unit_price": unit_price,
                "status": status,
                "total": round(quantity * unit_price, 2),
            })

        except (ValueError, KeyError, TypeError) as exc:
            errors.append(
                f"Row {row_number}: {exc}"
            )

    if errors:
        raise ValueError(
            "Data validation failed:\n" +
            "\n".join(errors)
        )

    return valid_records