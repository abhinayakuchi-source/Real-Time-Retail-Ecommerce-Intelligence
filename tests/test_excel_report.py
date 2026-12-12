from datetime import datetime

import numpy as np
import pandas as pd
import pytest

from src.analytics.excel_report import build_workbook

MONTHS = pd.date_range("2020-01-01", periods=6, freq="MS")


def _frames():
    monthly = pd.DataFrame({"month_start": MONTHS, "kpi_orders": [10] * 6,
                            "orders_with_items": [9] * 6,
                            "items_revenue": [100.0] * 6, "freight_total": [10.0] * 6})
    category = pd.DataFrame({"product_category": ["a", "b", "c"], "orders": 1, "items_sold": 1,
                             "items_revenue": [200.0, 300.0, 100.0], "freight_total": 1.0,
                             "avg_item_price": 1.0})
    state = pd.DataFrame({"customer_state": ["SP"], "orders": [1], "unique_customers": [1],
                          "items_revenue": [1.0], "freight_total": [1.0]})
    orders = pd.DataFrame({
        "order_id": ["o1", "o2"], "purchase_month": [MONTHS[0], MONTHS[1]],
        "order_status": ["delivered", "canceled"], "customer_state": ["SP", "SP"],
        "is_kpi_order": ["Yes", "No"], "items_revenue": [100.0, 5.0],
        "freight_total": [1.0, 1.0], "review_score": [5.0, np.nan],
        "delivery_days": [10.0, np.nan], "delivery_delay_days": [-1.0, np.nan],
        "is_delivered_on_time": ["Yes", None]})
    return monthly, category, state, orders


def test_workbook_has_expected_sheets():
    wb = build_workbook(*_frames(), generated_at=datetime(2030, 1, 1))
    assert wb.sheetnames == ["README", "Summary", "Monthly_Analysis", "Data_Monthly",
                             "Data_Category", "Data_State", "Data_Orders"]


def test_summary_values_are_formulas_not_pasted_numbers():
    wb = build_workbook(*_frames())
    ws = wb["Summary"]
    for row in range(4, 11):
        assert str(ws.cell(row=row, column=2).value).startswith("=")


def test_category_sheet_sorted_by_revenue_descending():
    wb = build_workbook(*_frames())
    ws = wb["Data_Category"]
    assert [ws.cell(row=r, column=1).value for r in (2, 3, 4)] == ["b", "a", "c"]


def test_tables_have_unique_names_and_valid_headers():
    wb = build_workbook(*_frames())
    names = []
    for ws in wb.worksheets:
        for table in ws.tables.values():
            names.append(table.name)
            headers = [c.value for c in ws[1][: ws.max_column]]
            assert len(set(headers)) == len(headers)
    assert len(names) == len(set(names)) == 4


def test_missing_columns_and_empty_data_rejected():
    monthly, category, state, orders = _frames()
    with pytest.raises(ValueError):
        build_workbook(monthly.drop(columns=["items_revenue"]), category, state, orders)
    with pytest.raises(ValueError):
        build_workbook(monthly.iloc[0:0], category, state, orders)


def test_null_review_score_is_written_as_empty_cell():
    wb = build_workbook(*_frames())
    assert wb["Data_Orders"].cell(row=3, column=8).value is None


def test_no_unsupported_dynamic_functions():
    wb = build_workbook(*_frames())
    banned = ("XLOOKUP", "FILTER(", "SORT(", "UNIQUE(", "SEQUENCE(")
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if isinstance(cell.value, str) and cell.value.startswith("="):
                    assert not any(b in cell.value.upper() for b in banned)