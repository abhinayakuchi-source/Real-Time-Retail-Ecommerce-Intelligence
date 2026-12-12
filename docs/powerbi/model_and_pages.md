# Power BI Model and Report Pages

## Part A: Connect and load

Home > Get Data > PostgreSQL database. Server `localhost:5432`, Database `retail_intelligence`,
mode **Import**, credentials: Database, user `retail_app`. (If Power BI asks for the Npgsql
provider, install it, then reopen Power BI.) Load these tables:

| Schema | Tables |
|---|---|
| core | dim_date, dim_customers, dim_products, dim_sellers, fact_orders, fact_order_items, fact_payments |
| analytics | customer_rfm, sales_forecast, daily_anomalies, v_cohort_retention |

Do not load `raw`, `staging`, `sim` or `core.fx_rates`.

## Part B: Table settings

- `dim_date`: Table tools > Mark as date table > `full_date`. Sort `month_name` by `month_num`
  and `day_name` by `iso_day_of_week`.
- Hide key columns (`*_key`, `order_id`, `product_id`, `seller_id`, `customer_unique_id`) in
  report view, and set their summarization to "Don't summarize".
- Add this calculated column to `fact_orders` (same buckets as `src/analytics/delivery.py`):

```
Delay Bucket =
SWITCH(
    TRUE(),
    ISBLANK(fact_orders[delivery_delay_days]), "not delivered",
    fact_orders[delivery_delay_days] <= 0, "on time or early",
    fact_orders[delivery_delay_days] <= 3, "1-3 days late",
    fact_orders[delivery_delay_days] <= 7, "4-7 days late",
    "8+ days late"
)
```

Sort `Delay Bucket` with a helper column if you want a fixed display order.

## Part C: Relationships (Model view)

All are many-to-one, single direction, active. Never turn on bidirectional filtering.

| From (many) | To (one) |
|---|---|
| fact_orders[purchase_date_key] | dim_date[date_key] |
| fact_orders[customer_unique_id] | dim_customers[customer_unique_id] |
| fact_order_items[order_id] | fact_orders[order_id] |
| fact_order_items[product_id] | dim_products[product_id] |
| fact_order_items[seller_id] | dim_sellers[seller_id] |
| fact_payments[order_id] | fact_orders[order_id] |
| customer_rfm[customer_unique_id] | dim_customers[customer_unique_id] |

`sales_forecast`, `daily_anomalies` and `v_cohort_retention` stay unrelated. Use their own date
columns on the axis.

Consequences to remember:
- A category or seller slicer filters item measures only. Use `Item Revenue`, `Category Orders`
  and similar there, not `KPI Orders`.
- Orders missing a customer, or items missing a product or seller, show as a blank group. The
  matching counts appear as WARN lines in `scripts/run_core.py`.

## Part D: Verify before building visuals

1. Row counts in Power Query should equal the tables in the database.
2. Run `python scripts/powerbi_reference_values.py`.
3. Put each measure on a card with no slicers selected and compare it with the SQL value.
   A mismatch means a relationship or measure problem. Fix it before building pages.

Every page gets a text box: "Source: Olist Brazilian E-Commerce dataset. Simulated data is not
included. KPI orders exclude canceled and unavailable."

## Page 1: Executive Overview
- Cards: KPI Orders, Items Revenue, Average Order Value, Unique Customers, On-Time Delivery %,
  Average Review Score.
- Line: Items Revenue by `dim_date[year_month]`.
- Bar: Item Revenue by `dim_products[product_category]`, top 5.
- Slicers: `dim_date[year]`, `dim_customers[customer_state]`.

## Page 2: Sales Analytics
- Cards: Items Revenue, Freight Total, Items Sold, Cancellation Rate %.
- Line: Items Revenue and Revenue 3M Moving Avg by `year_month`.
- Column: Revenue MoM % by `year_month`.
- Bar: Items Revenue by `dim_customers[customer_state]`.
- Bar: Payment Value by `fact_payments[payment_type]` (reconciliation view, labeled).
- Matrix: `year` by `quarter` with Items Revenue (add YoY % only where a prior year exists).

## Page 3: Customer Analytics
- Cards: Unique Customers, Repeat Customer Rate %, Revenue Per Customer, Scored Customers (RFM).
- Bar: RFM Revenue Share % by `customer_rfm[rfm_segment]`.
- Table: `rfm_segment` with Scored Customers (RFM), Average Recency Days (RFM), RFM Revenue.
- Matrix: `v_cohort_retention[cohort_month]` rows, `month_index` columns, Average of
  `retention_pct`, with a colour scale. Add a note that later cohorts have less history.
- Note box: "RFM and cohort tables are snapshots and ignore date slicers."

## Page 4: Product Analytics
- Cards: Item Revenue, Average Item Price, Active Sellers, Category Orders.
- Bar: Item Revenue by `product_category`, top 10.
- Treemap: Item Revenue Share % by `product_category`.
- Table: `dim_sellers[seller_id]` and `seller_state` with Item Revenue and Category Orders, top 10.
- Slicers: `product_category`, `dim_sellers[seller_state]`.

## Page 5: Delivery & Operations
- Cards: On-Time Delivery %, Average Delivery Days, Average Delay Days, Late Orders.
- Line: On-Time Delivery % by `year_month`.
- Bar: Average Delivery Days by `customer_state`.
- Column: Average Review Score by `Delay Bucket`.
- Column: Total Orders (All) by `order_status`.

## Page 6: Forecasting & Trends
- Title text: "Forecast = model output, not observed data."
- Line: x = `sales_forecast[month_start]`; Actual Revenue (Forecast Table), Forecast Revenue, and
  `lower_95` / `upper_95` as a band.
- Cards: Anomaly Days (Orders); the model name from `sales_forecast[model]` (forecast rows).
- Line: `daily_anomalies[orders]` by `order_date`.
- Table: `daily_anomalies` filtered to `is_anomaly_orders` = TRUE, showing `order_date`,
  `orders`, `robust_z_orders`, `direction_orders`. Add the note: "A flag is statistical, not an
  explanation."