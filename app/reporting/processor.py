from collections import defaultdict
from datetime import date


def generate_summary(
    transactions: list[dict],
    report_date: date
) -> dict:

    daily_records = [
        item for item in transactions
        if item["order_date"] == report_date.isoformat()
    ]

    completed = [
        item for item in daily_records
        if item["status"] == "completed"
    ]

    cancelled = [
        item for item in daily_records
        if item["status"] == "cancelled"
    ]

    refunded = [
        item for item in daily_records
        if item["status"] == "refunded"
    ]

    revenue = sum(item["total"] for item in completed)

    refund_amount = sum(
        item["total"] for item in refunded
    )

    product_sales = defaultdict(int)

    for item in completed:
        product_sales[item["product"]] += item["quantity"]

    return {
        "report_date": report_date.isoformat(),
        "total_transactions": len(daily_records),
        "completed_orders": len(completed),
        "cancelled_orders": len(cancelled),
        "refunded_orders": len(refunded),
        "gross_revenue": round(revenue, 2),
        "refund_amount": round(refund_amount, 2),
        "net_revenue": round(revenue - refund_amount, 2),
        "average_order_value": round(
            revenue / len(completed), 2
        ) if completed else 0,
        "top_products": dict(
            sorted(
                product_sales.items(),
                key=lambda item: item[1],
                reverse=True
            )
        ),
    }