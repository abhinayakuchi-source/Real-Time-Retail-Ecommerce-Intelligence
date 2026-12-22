# Architecture

```mermaid
flowchart LR
    A[Olist CSVs<br/>9 + 2 marketing files] --> B[Validate + load<br/>load_raw / run_incremental]
    X[Frankfurter FX API<br/>external rates] --> F[core.fx_rates]
    B --> R[(raw)]
    R --> S[(staging<br/>typed, de-duplicated)]
    S --> C[(core<br/>star schema)]
    C --> V[(analytics<br/>views + result tables)]
    SIM[Order simulator<br/>SYNTHETIC] --> M[(sim)]
    V --> PBI[Power BI<br/>6 pages, 41 DAX measures]
    V --> ST[Streamlit<br/>7 pages]
    V --> XL[Excel workbook]
    M --> ST
    O[(ops<br/>runs, watermarks, validation)] -.tracks.- B
    O -.tracks.- C
```

## Layers

| Schema | Purpose |
|---|---|
| raw | CSVs as text, exact source column names, audit columns |
| staging | Typed, trimmed, de-duplicated; typo columns renamed |
| core | Star schema: dim_date, dim_customers, dim_products, dim_sellers, dim_geolocation, fact_orders, fact_order_items, fact_payments, fact_reviews, fact_marketing_funnel, fx_rates |
| analytics | Business views and result tables (RFM, forecast, anomalies) |
| ops | etl_runs, etl_watermark, validation_results |
| sim | SIMULATED orders only |

## Design decisions

- **One definition per metric.** KPI order, revenue, average order value and on-time are defined once in SQL (`core` flags and `analytics` views). Power BI, Streamlit and Excel reuse them.
- **No double counting.** Items and payments are aggregated to order grain before joining. Revenue is the sum of item price. Freight and payments are reported separately.
- **Customer identity.** `customer_unique_id`, never the per-order `customer_id`.
- **Raw is lossless.** Source duplicates are kept in raw and removed in staging by documented rules.
- **Reproducible loads.** Full refresh runs in one transaction. Incremental loading is insert-only and keyed by file fingerprints, so reruns add nothing.
- **Simulated data is isolated.** It lives in `sim`, is flagged by a CHECK constraint, and appears only on one clearly labeled Streamlit page.
- **Evidence over assertion.** Forecast models are chosen by backtest. Hypothesis tests report effect sizes with a multiple-testing correction. CLV projections use an explicit, user-set assumption.