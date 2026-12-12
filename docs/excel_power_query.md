# Excel and Power Query Guide

Workbook: `excel/retail_intelligence.xlsx` (built by `python scripts/export_excel.py`).
All data is real Olist data. Simulated orders and FX rates are not included.

## Part A: Pivot tables (build these in Excel)

Click inside `tbl_orders` on `Data_Orders`, then Insert > PivotTable > New Worksheet.
Every row in `tbl_orders` is one order, so Count of `order_id` is a safe order count.

| Pivot | Filters | Rows | Values |
|---|---|---|---|
| 1. Revenue by month | `is_kpi_order` = Yes | `purchase_month` | Sum of `items_revenue`; Count of `order_id` |
| 2. State performance | `is_kpi_order` = Yes | `customer_state` | Count of `order_id`; Sum of `items_revenue`; Average of `review_score` |
| 3. Reviews vs timeliness | `is_kpi_order` = Yes | `is_delivered_on_time` | Count of `order_id`; Average of `review_score` |
| 4. Status mix | none | `order_status` | Count of `order_id` |

Checks: Pivot 1's revenue grand total should equal `Summary!B6`. Pivot 3 has a blank group for
orders with no delivery date; leave it visible, it is a real data condition.
Add a slicer on `is_kpi_order` and one on `customer_state`, then insert a PivotChart from Pivot 1.

## Part B: Lookup formulas to practise (INDEX/MATCH)

On a new sheet, with a state code in A2:

    =INDEX(Data_State!$D$2:$D$100, MATCH(A2, Data_State!$A$2:$A$100, 0))

returns that state's items revenue. If you use Excel 365, `XLOOKUP` does the same, but the
generated workbook avoids it so it opens correctly everywhere.

## Part C: Power Query (Data > Get Data > Launch Power Query Editor > Advanced Editor)

### Query 1: orders from PostgreSQL (needs the PostgreSQL connector; Excel prompts for the retail_app credentials)

```
let
    Source = PostgreSQL.Database("localhost:5432", "retail_intelligence"),
    FactOrders = Source{[Schema = "core", Item = "fact_orders"]}[Data],
    KpiOrders = Table.SelectRows(FactOrders, each [is_kpi_order] = true),
    Kept = Table.SelectColumns(KpiOrders, {"order_id", "customer_unique_id", "order_status",
        "order_purchase_timestamp", "items_revenue", "freight_total", "review_score",
        "delivery_days", "delivery_delay_days", "is_delivered_on_time"}),
    Typed = Table.TransformColumnTypes(Kept, {{"order_purchase_timestamp", type datetime},
        {"items_revenue", type number}, {"freight_total", type number},
        {"review_score", Int64.Type}, {"delivery_days", type number},
        {"delivery_delay_days", Int64.Type}, {"is_delivered_on_time", type logical}}),
    AddMonth = Table.AddColumn(Typed, "purchase_month",
        each Date.StartOfMonth(DateTime.Date([order_purchase_timestamp])), type date),
    NoDuplicates = Table.Distinct(AddMonth, {"order_id"})
in
    NoDuplicates
```

### Query 2: monthly summary (reference Query 1, then Group By)

```
let
    Source = #"Query1",
    Grouped = Table.Group(Source, {"purchase_month"}, {
        {"kpi_orders", each Table.RowCount(_), Int64.Type},
        {"items_revenue", each List.Sum([items_revenue]), type number}}),
    Sorted = Table.Sort(Grouped, {{"purchase_month", Order.Ascending}})
in
    Sorted
```

Rename `Query1` to match your query's name. Query 2 should match `Data_Monthly` for the months
and revenue, apart from the orders-with-items column.

### Query 3: cleaning demo from the raw CSV (shows type fixing, trimming and de-duplication)

```
let
    Source = Csv.Document(File.Contents("F:\p\analytics projects\Data Analytics Project 1\data\raw\olist_orders_dataset.csv"),
        [Delimiter = ",", Encoding = 65001, QuoteStyle = QuoteStyle.Csv]),
    Promoted = Table.PromoteHeaders(Source, [PromoteAllScalars = true]),
    Typed = Table.TransformColumnTypes(Promoted, {
        {"order_purchase_timestamp", type datetime},
        {"order_delivered_customer_date", type datetime},
        {"order_estimated_delivery_date", type datetime}}, "en-US"),
    Cleaned = Table.TransformColumns(Typed, {{"order_status", each Text.Lower(Text.Trim(_)), type text}}),
    NoDuplicates = Table.Distinct(Cleaned, {"order_id"}),
    KpiOnly = Table.SelectRows(NoDuplicates,
        each [order_status] <> "canceled" and [order_status] <> "unavailable")
in
    KpiOnly
```

Use your own project path in the `File.Contents` line. Empty timestamp cells arrive as null, which
is correct (undelivered orders have no delivery date).

## Part D: Document your findings

Only after running everything, write 3 to 5 bullets in your README using numbers shown in
your own `Summary` sheet. Do not write numbers from this guide or from memory.