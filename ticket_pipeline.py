"""A small data pipeline for ticket orders: load -> validate -> clean -> summarise.

Run it with:  python ticket_pipeline.py orders.csv
It prints a sales summary per event and exits with code 1 when too many orders are invalid,
so a CI step that runs it fails on bad data.
"""
import csv
import sys

REQUIRED_FIELDS = ("order_id", "event_id", "quantity", "unit_price", "status")
VALID_STATUSES = {"paid", "refunded", "pending"}
MAX_REJECTED_RATIO = 0.2


def load_orders(path):
    """Read the CSV file and return one dict per row (all values are strings)."""
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def validate_order(row):
    """Return a list of problems with one raw order. An empty list means the order is valid."""
    errors = []
    for field in REQUIRED_FIELDS:
        if not (row.get(field) or "").strip():
            errors.append(f"missing {field}")
    if errors:
        return errors

    try:
        if int(row["quantity"]) <= 0:
            errors.append("quantity must be positive")
    except ValueError:
        errors.append("quantity is not an integer")

    try:
        if float(row["unit_price"]) < 0:
            errors.append("unit_price is negative")
    except ValueError:
        errors.append("unit_price is not a number")

    if row["status"] not in VALID_STATUSES:
        errors.append(f"unknown status {row['status']!r}")
    return errors


def clean_orders(rows):
    """Split raw rows into (valid orders with typed values, rejected rows with their errors)."""
    valid, rejected = [], []
    for row in rows:
        errors = validate_order(row)
        if errors:
            rejected.append({"row": row, "errors": errors})
            continue
        valid.append({
            "order_id": row["order_id"].strip(),
            "event_id": row["event_id"].strip(),
            "quantity": int(row["quantity"]),
            "unit_price": float(row["unit_price"]),
            "status": row["status"],
        })
    return valid, rejected


def summarise(orders):
    """Per event: tickets sold and revenue (paid orders only) and number of refunds."""
    summary = {}
    for order in orders:
        event = summary.setdefault(order["event_id"], {"tickets": 0, "revenue": 0.0, "refunds": 0})
        if order["status"] == "paid":
            event["tickets"] += order["quantity"]
            event["revenue"] += order["quantity"] * order["unit_price"]
        elif order["status"] == "refunded":
            event["refunds"] += 1
    return summary


def main(path):
    rows = load_orders(path)
    valid, rejected = clean_orders(rows)
    print(f"Loaded {len(rows)} orders: {len(valid)} valid, {len(rejected)} rejected")
    for r in rejected:
        print(f"  rejected order {r['row'].get('order_id') or '?'}: {', '.join(r['errors'])}")
    for event_id, s in sorted(summarise(valid).items()):
        print(f"{event_id:<22} tickets={s['tickets']:>3}  revenue={s['revenue']:>8.2f} EUR  refunds={s['refunds']}")

    ratio = len(rejected) / len(rows) if rows else 0
    if ratio > MAX_REJECTED_RATIO:
        print(f"FAIL: {ratio:.0%} of orders rejected (limit {MAX_REJECTED_RATIO:.0%})")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else "orders.csv"))
