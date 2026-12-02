import pytest

import runpy
import sys

from ticket_pipeline import clean_orders, load_orders, main, summarise, validate_order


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
    assert len(valid) == 1
    assert len(rejected) == 1
    assert valid[0]["quantity"] == 2
    assert isinstance(valid[0]["quantity"], int)
    assert any("quantity" in error for error in rejected[0]["errors"])


def test_summarise_counts_only_paid_tickets():
    orders = [
        {"order_id": "1", "event_id": "e1", "quantity": 2, "unit_price": 10.0, "status": "paid"},
        {"order_id": "2", "event_id": "e1", "quantity": 5, "unit_price": 10.0, "status": "pending"},
    ]
    summary = summarise(orders)
    assert summary["e1"]["tickets"] == 2
    assert summary["e1"]["revenue"] == 20.0


def test_summarise_counts_refunds_without_revenue():
    orders = [
        {"order_id": "1", "event_id": "e1", "quantity": 3, "unit_price": 10.0, "status": "refunded"},
    ]
    assert summarise(orders) == {"e1": {"tickets": 0, "revenue": 0.0, "refunds": 1}}


def write_csv(tmp_path, lines):
    csv_file = tmp_path / "orders.csv"
    csv_file.write_text("order_id,event_id,quantity,unit_price,status\n" + "".join(l + "\n" for l in lines))
    return csv_file


def test_main_prints_summary_and_returns_zero(tmp_path, capsys):
    csv_file = write_csv(tmp_path, [
        "1,porto-jazz-fest,2,35.0,paid",
        "2,porto-jazz-fest,1,35.0,refunded",
    ])
    assert main(csv_file) == 0
    out = capsys.readouterr().out
    assert "Loaded 2 orders: 2 valid, 0 rejected" in out
    assert "porto-jazz-fest" in out
    assert "tickets=  2" in out
    assert "refunds=1" in out


def test_main_reports_rejected_rows_within_limit(tmp_path, capsys):
    # 1 bad row out of 5 = 20%, exactly at the limit, so it still passes
    csv_file = write_csv(tmp_path, [f"{i},e1,1,10.0,paid" for i in range(1, 5)] + [",e1,1,10.0,paid"])
    assert main(csv_file) == 0
    out = capsys.readouterr().out
    assert "rejected order ?: missing order_id" in out


def test_main_fails_when_too_many_rows_are_rejected(tmp_path, capsys):
    csv_file = write_csv(tmp_path, ["1,e1,1,10.0,paid", "2,e1,0,10.0,paid"])
    assert main(csv_file) == 1
    out = capsys.readouterr().out
    assert "rejected order 2: quantity must be positive" in out
    assert "FAIL: 50% of orders rejected (limit 20%)" in out


def test_main_handles_empty_file(tmp_path, capsys):
    assert main(write_csv(tmp_path, [])) == 0
    assert "Loaded 0 orders: 0 valid, 0 rejected" in capsys.readouterr().out


def test_script_entry_point_exits_with_main_status(tmp_path, monkeypatch):
    csv_file = write_csv(tmp_path, ["1,e1,1,10.0,paid"])
    monkeypatch.setattr(sys, "argv", ["ticket_pipeline.py", str(csv_file)])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("ticket_pipeline", run_name="__main__")
    assert exc.value.code == 0


def test_script_entry_point_defaults_to_orders_csv(tmp_path, monkeypatch):
    write_csv(tmp_path, ["1,e1,1,10.0,paid"])
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(sys, "argv", ["ticket_pipeline.py"])
    with pytest.raises(SystemExit) as exc:
        runpy.run_module("ticket_pipeline", run_name="__main__")
    assert exc.value.code == 0
