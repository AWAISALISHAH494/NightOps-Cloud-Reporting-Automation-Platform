import json
from html import escape
from pathlib import Path


def generate_reports(
    summary: dict,
    output_dir: Path
) -> list[Path]:

    output_dir.mkdir(parents=True, exist_ok=True)

    report_date = summary["report_date"]

    json_file = output_dir / f"report_{report_date}.json"
    html_file = output_dir / f"report_{report_date}.html"

    # JSON report
    with json_file.open("w", encoding="utf-8") as file:
        json.dump(summary, file, indent=4)

    # HTML report
    rows = ""

    for product, quantity in summary["top_products"].items():
        rows += (
            f"<tr><td>{escape(product)}</td>"
            f"<td>{quantity}</td></tr>"
        )

    html_content = f"""
    <!DOCTYPE html>
    <html lang="en">
    <head>
        <meta charset="UTF-8">
        <title>NightOps Daily Report</title>
        <style>
            body {{
                font-family: Arial, sans-serif;
                margin: 40px;
                background: #f4f6f8;
            }}
            .container {{
                background: white;
                padding: 30px;
                border-radius: 10px;
            }}
            table {{
                width: 100%;
                border-collapse: collapse;
            }}
            th, td {{
                padding: 12px;
                border-bottom: 1px solid #ddd;
                text-align: left;
            }}
        </style>
    </head>
    <body>
        <div class="container">
            <h1>NightOps Daily Report</h1>
            <h3>Date: {escape(report_date)}</h3>

            <h2>Financial Summary</h2>
            <p>Gross Revenue: ${summary['gross_revenue']:.2f}</p>
            <p>Refunds: ${summary['refund_amount']:.2f}</p>
            <p>Net Revenue: ${summary['net_revenue']:.2f}</p>
            <p>Average Order Value: ${summary['average_order_value']:.2f}</p>

            <h2>Order Summary</h2>
            <p>Total Transactions: {summary['total_transactions']}</p>
            <p>Completed: {summary['completed_orders']}</p>
            <p>Cancelled: {summary['cancelled_orders']}</p>
            <p>Refunded: {summary['refunded_orders']}</p>

            <h2>Top Products</h2>
            <table>
                <tr>
                    <th>Product</th>
                    <th>Units Sold</th>
                </tr>
                {rows}
            </table>
        </div>
    </body>
    </html>
    """

    html_file.write_text(
        html_content,
        encoding="utf-8"
    )

    return [json_file, html_file]