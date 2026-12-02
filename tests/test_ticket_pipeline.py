import pytest

from ticket_pipeline import clean_orders, load_orders, summarise, validate_order


@pytest.fixture
def good_row():
    return {"order_id": "1", "event_id": "porto-jazz-fest", "quantity": "2",
            "unit_price": "35.0", "status": "paid"}


def test_load_orders_reads_every_row(tmp_path):
    csv_file = tmp_path / "orders.csv"
    csv_file.write_text(
        "order_id,event_id,quantity,unit_price,status\n"
        "1,porto-jazz-fest,2,35.0,paid\n"
        "2,braga-food-week,1,15.0,refunded\n"
    )
    rows = load_orders(csv_file)
    assert len(rows) == 2
    assert rows[0]["event_id"] == "porto-jazz-fest"


def test_valid_order_has_no_errors(good_row):
    assert validate_order(good_row) == []


def test_missing_field_is_reported(good_row):
    good_row["event_id"] = ""
    assert validate_order(good_row) == ["missing event_id"]


@pytest.mark.parametrize("field, value, expected", [
    ("quantity", "two", "quantity is not an integer"),
    ("quantity", "-1", "quantity must be positive"),
    ("unit_price", "-5", "unit_price is negative"),
    ("unit_price", "free", "unit_price is not a number"),
    ("status", "cancelled", "unknown status 'cancelled'"),
])
def test_invalid_values_are_reported(good_row, field, value, expected):
    good_row[field] = value
    assert validate_order(good_row) == [expected]


def test_clean_orders_splits_valid_and_rejected(good_row):
    bad_row = {**good_row, "order_id": "2", "quantity": "0"}
    valid, rejected = clean_orders([good_row, bad_row])
    # TODO(1): assert that there is exactly 1 valid order and 1 rejected row
    # TODO(2): assert that the valid order's quantity is the int 2 (not the string "2"),
    #          and that the rejected row's errors mention "quantity"


def test_summarise_counts_only_paid_tickets():
    orders = [
        {"order_id": "1", "event_id": "e1", "quantity": 2, "unit_price": 10.0, "status": "paid"},
        {"order_id": "2", "event_id": "e1", "quantity": 5, "unit_price": 10.0, "status": "pending"},
    ]
    # TODO(3): call summarise(orders)
    # TODO(4): assert that e1 has 2 tickets and 20.0 revenue (the pending order is not counted)
    pass
