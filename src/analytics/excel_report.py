"""Build the Excel workbook: data tables from the database plus formula-driven analysis.

Totals, ratios and growth are Excel formulas, so they recalculate if the data changes.
No XLOOKUP/dynamic-array functions are used (INDEX, SUMIFS, COUNTIFS, AVERAGEIFS only).
"""
from __future__ import annotations

from datetime import datetime
from typing import Dict, List, Optional, Sequence

import pandas as pd
from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.table import Table, TableStyleInfo

FONT = "Arial"
HEADER_FILL = PatternFill("solid", start_color="1F3864")
HEADER_FONT = Font(name=FONT, bold=True, color="FFFFFF")
BOLD = Font(name=FONT, bold=True)
TITLE = Font(name=FONT, bold=True, size=14)
NOTE = Font(name=FONT, italic=True, color="595959")
MONEY = "#,##0.00"
INT = "#,##0"
PCT = "0.0%"
MONTH = "yyyy-mm"

MONTHLY_COLS = ["month_start", "kpi_orders", "orders_with_items", "items_revenue", "freight_total"]
CATEGORY_COLS = ["product_category", "orders", "items_sold", "items_revenue",
                 "freight_total", "avg_item_price"]
STATE_COLS = ["customer_state", "orders", "unique_customers", "items_revenue", "freight_total"]
ORDER_COLS = ["order_id", "purchase_month", "order_status", "customer_state", "is_kpi_order",
              "items_revenue", "freight_total", "review_score", "delivery_days",
              "delivery_delay_days", "is_delivered_on_time"]

FORMATS: Dict[str, str] = {
    "month_start": MONTH, "purchase_month": MONTH,
    "kpi_orders": INT, "orders_with_items": INT, "orders": INT, "items_sold": INT,
    "unique_customers": INT, "review_score": "0",
    "items_revenue": MONEY, "freight_total": MONEY, "avg_item_price": MONEY,
    "delivery_days": "0.00", "delivery_delay_days": "0",
}


def _check(df: pd.DataFrame, cols: Sequence[str], name: str) -> None:
    missing = [c for c in cols if c not in df.columns]
    if missing:
        raise ValueError(f"{name}: missing columns {missing}")
    if df.empty:
        raise ValueError(f"{name}: no rows (build core and analytics first)")


def _write_table(wb: Workbook, sheet: str, table_name: str, df: pd.DataFrame,
                 cols: Sequence[str]) -> int:
    """Write df as an Excel Table starting at A1. Returns the number of data rows."""
    _check(df, cols, sheet)
    ws = wb.create_sheet(sheet)
    data = df[list(cols)].copy()
    for c in cols:
        if pd.api.types.is_datetime64_any_dtype(data[c]):
            data[c] = data[c].dt.date
    rows = data.astype(object).where(pd.notna(data), None).values.tolist()
    ws.append(list(cols))
    for row in rows:
        ws.append(row)
    n = len(rows)
    for idx, col in enumerate(cols, start=1):
        head = ws.cell(row=1, column=idx)
        head.font, head.fill = HEADER_FONT, HEADER_FILL
        fmt = FORMATS.get(col)
        if fmt:
            for r in range(2, n + 2):
                ws.cell(row=r, column=idx).number_format = fmt
        width = max(len(col), 12) + 2
        ws.column_dimensions[get_column_letter(idx)].width = min(width, 40)
    table = Table(displayName=table_name, ref=f"A1:{get_column_letter(len(cols))}{n + 1}")
    table.tableStyleInfo = TableStyleInfo(name="TableStyleLight9", showRowStripes=True)
    ws.add_table(table)
    ws.freeze_panes = "A2"
    return n


def _rng(sheet: str, col: str, n: int) -> str:
    return f"{sheet}!${col}$2:${col}${n + 1}"


def _monthly_analysis(wb: Workbook, n: int) -> None:
    ws = wb.create_sheet("Monthly_Analysis")
    heads = ["Month", "KPI orders", "Orders with items", "Items revenue (BRL)",
             "Avg order value (BRL)", "MoM revenue growth", "3-month avg revenue (BRL)"]
    ws.append(heads)
    for i, h in enumerate(heads, start=1):
        c = ws.cell(row=1, column=i)
        c.font, c.fill = HEADER_FONT, HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center")
        ws.column_dimensions[get_column_letter(i)].width = 20
    for r in range(2, n + 2):
        ws.cell(row=r, column=1, value=f"=Data_Monthly!A{r}").number_format = MONTH
        ws.cell(row=r, column=2, value=f"=Data_Monthly!B{r}").number_format = INT
        ws.cell(row=r, column=3, value=f"=Data_Monthly!C{r}").number_format = INT
        ws.cell(row=r, column=4, value=f"=Data_Monthly!D{r}").number_format = MONEY
        ws.cell(row=r, column=5, value=f'=IF(C{r}=0,"",D{r}/C{r})').number_format = MONEY
        if r >= 3:  # only compare with the previous row when it is the previous calendar month
            ws.cell(row=r, column=6,
                    value=f'=IF(OR(D{r-1}=0,EDATE(A{r-1},1)<>A{r}),"",D{r}/D{r-1}-1)'
                    ).number_format = PCT
        if r >= 4:
            ws.cell(row=r, column=7,
                    value=f'=IF(EDATE(A{r-2},2)=A{r},AVERAGE(D{r-2}:D{r}),"")'
                    ).number_format = MONEY
    ws.freeze_panes = "A2"
    note_row = n + 3
    ws.cell(row=note_row, column=1,
            value="Growth and moving average are blank where a calendar month is missing "
                  "from the data, so non-adjacent months are never compared.").font = NOTE

    chart = LineChart()
    chart.title = "Monthly items revenue (BRL)"
    chart.y_axis.title = "Revenue (BRL)"
    chart.x_axis.title = "Month"
    chart.add_data(Reference(ws, min_col=4, min_row=1, max_row=n + 1), titles_from_data=True)
    chart.set_categories(Reference(ws, min_col=1, min_row=2, max_row=n + 1))
    chart.x_axis.number_format = MONTH
    chart.legend = None
    chart.roundedCorners = False
    chart.title.overlay = False
    chart.x_axis.title.overlay = False
    chart.y_axis.title.overlay = False
    chart.x_axis.delete = False
    chart.y_axis.delete = False
    chart.height, chart.width = 8, 20
    ws.add_chart(chart, "I2")


def _summary(wb: Workbook, n_m: int, n_c: int, n_o: int) -> None:
    ws = wb.create_sheet("Summary", 0)
    ws.column_dimensions["A"].width = 44
    ws.column_dimensions["B"].width = 22
    ws.column_dimensions["C"].width = 22
    ws.column_dimensions["D"].width = 16
    ws["A1"] = "Retail Intelligence: Summary (all values are Excel formulas)"
    ws["A1"].font = TITLE

    m = lambda col: _rng("Data_Monthly", col, n_m)  # noqa: E731
    o = lambda col: _rng("Data_Orders", col, n_o)   # noqa: E731
    c = lambda col: _rng("Data_Category", col, n_c)  # noqa: E731
    on_yes = f'COUNTIFS({o("E")},"Yes",{o("K")},"Yes")'
    on_no = f'COUNTIFS({o("E")},"Yes",{o("K")},"No")'
    kpis = [
        ("KPI orders (not canceled/unavailable)", f"=SUM({m('B')})", INT),
        ("KPI orders with at least one item", f"=SUM({m('C')})", INT),
        ("Items revenue (BRL, sum of item price)", f"=SUM({m('D')})", MONEY),
        ("Freight (BRL, reported separately)", f"=SUM({m('E')})", MONEY),
        ("Average order value (BRL)", '=IF(B5=0,"",B6/B5)', MONEY),
        ("Average review score (KPI orders)",
         f'=IFERROR(AVERAGEIFS({o("H")},{o("E")},"Yes"),"")', "0.00"),
        ("On-time delivery % (KPI orders with a delivery date)",
         f'=IF({on_yes}+{on_no}=0,"",{on_yes}/({on_yes}+{on_no}))', PCT),
    ]
    for i, h in enumerate(["Metric", "Value"], start=1):
        cell = ws.cell(row=3, column=i, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    for i, (label, formula, fmt) in enumerate(kpis, start=4):
        ws.cell(row=i, column=1, value=label).font = Font(name=FONT)
        ws.cell(row=i, column=2, value=formula).number_format = fmt

    r = 4 + len(kpis) + 1
    ws.cell(row=r, column=1, value="Reconciliation checks").font = BOLD
    ws.cell(row=r + 1, column=1, value="Order-level revenue minus monthly revenue (expect 0)")
    ws.cell(row=r + 1, column=2,
            value=f'=ROUND(SUMIFS({o("F")},{o("E")},"Yes")-B6,2)').number_format = MONEY
    ws.cell(row=r + 2, column=1, value="Category revenue minus monthly revenue (expect 0)")
    ws.cell(row=r + 2, column=2, value=f"=ROUND(SUM({c('D')})-B6,2)").number_format = MONEY
    ws.cell(row=r + 3, column=1,
            value="A non-zero check means the sheets disagree: investigate before using the numbers."
            ).font = NOTE

    t = r + 5
    ws.cell(row=t, column=1, value="Top product categories by items revenue").font = BOLD
    for i, h in enumerate(["Category", "Items revenue (BRL)", "Share of category total"], start=1):
        cell = ws.cell(row=t + 1, column=i, value=h)
        cell.font, cell.fill = HEADER_FONT, HEADER_FILL
    top = min(10, n_c)
    for k in range(1, top + 1):
        row = t + 1 + k
        ws.cell(row=row, column=1, value=f"=INDEX({c('A')},{k})")
        ws.cell(row=row, column=2, value=f"=INDEX({c('D')},{k})").number_format = MONEY
        ws.cell(row=row, column=3,
                value=f'=IF(SUM({c("D")})=0,"",B{row}/SUM({c("D")}))').number_format = PCT
    ws.cell(row=t + top + 2, column=1,
            value="Data_Category is sorted by revenue (descending) when the workbook is built."
            ).font = NOTE


def _readme(wb: Workbook, generated_at: datetime, db_name: str) -> None:
    ws = wb.create_sheet("README", 0)
    ws.column_dimensions["A"].width = 110
    lines: List[tuple] = [
        ("Retail Intelligence: Excel workbook", TITLE),
        (f"Generated {generated_at:%Y-%m-%d %H:%M} by scripts/export_excel.py from database "
         f"'{db_name}'.", None),
        ("Source: Olist Brazilian E-Commerce dataset (real data). Simulated orders and external "
         "FX rates are NOT included.", None),
        ("", None),
        ("Sheets", BOLD),
        ("Summary: KPIs, reconciliation checks and top categories, all driven by formulas.", None),
        ("Monthly_Analysis: month-over-month growth and 3-month average, with a chart.", None),
        ("Data_Monthly / Data_Category / Data_State: query results from the analytics layer.", None),
        ("Data_Orders: one row per order (KPI flag, state, revenue, review, delivery) "
         "for pivot tables.", None),
        ("", None),
        ("Definitions (same as the SQL views, Power BI and Streamlit)", BOLD),
        ("KPI order = order_status not 'canceled' or 'unavailable'.", None),
        ("Revenue = sum of item price (items_revenue). Freight is separate. Payments are never "
         "added to revenue.", None),
        ("Average order value = revenue / KPI orders that have at least one item.", None),
        ("On time = delivered date <= estimated date (compared by calendar day).", None),
        ("", None),
        ("Build pivot tables from Data_Orders: see docs/excel_power_query.md.", None),
        ("Formulas have no stored values until Excel opens the file; it recalculates on open.",
         NOTE),
    ]
    for i, (text, font) in enumerate(lines, start=1):
        cell = ws.cell(row=i, column=1, value=text)
        cell.font = font or Font(name=FONT)
        cell.alignment = Alignment(wrap_text=True, vertical="top")


def build_workbook(monthly: pd.DataFrame, category: pd.DataFrame, state: pd.DataFrame,
                   orders: pd.DataFrame, generated_at: Optional[datetime] = None,
                   db_name: str = "retail_intelligence") -> Workbook:
    generated_at = generated_at or datetime.now()
    monthly = monthly.sort_values("month_start").reset_index(drop=True)
    category = category.sort_values("items_revenue", ascending=False).reset_index(drop=True)
    state = state.sort_values("items_revenue", ascending=False).reset_index(drop=True)

    wb = Workbook()
    wb.remove(wb.active)
    try:  # default font for every cell without its own style
        wb._named_styles["Normal"].font = Font(name=FONT, size=10)
    except Exception:  # noqa: BLE001 - cosmetic only
        pass
    n_m = _write_table(wb, "Data_Monthly", "tbl_monthly", monthly, MONTHLY_COLS)
    n_c = _write_table(wb, "Data_Category", "tbl_category", category, CATEGORY_COLS)
    _write_table(wb, "Data_State", "tbl_state", state, STATE_COLS)
    n_o = _write_table(wb, "Data_Orders", "tbl_orders", orders, ORDER_COLS)
    _monthly_analysis(wb, n_m)
    _summary(wb, n_m, n_c, n_o)
    _readme(wb, generated_at, db_name)
    order = ["README", "Summary", "Monthly_Analysis", "Data_Monthly", "Data_Category",
             "Data_State", "Data_Orders"]
    wb._sheets = [wb[name] for name in order]
    wb.active = 1
    wb.calculation.fullCalcOnLoad = True
    return wb