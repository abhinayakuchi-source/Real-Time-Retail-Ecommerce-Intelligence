# DAX Measures

Conventions
- KPI order = `fact_orders[is_kpi_order] = TRUE()` (status not `canceled` or `unavailable`).
- Revenue = sum of item price. Freight and payments are separate and never added to revenue.
- Customer = `customer_unique_id`, never `customer_id`.
- Create every measure in the table named under "Home table". Format as noted in each Notes line.
- Reference values for cards with no slicers applied: `python scripts/powerbi_reference_values.py`.

## Sales

### 1. Total Orders (All)
- **Home table:** fact_orders
- **Purpose:** Every order in the data, regardless of status.
- **Notes:** Whole number. Grain: one row per order_id.
```dax
Total Orders (All) = COUNTROWS(fact_orders)
```

### 2. KPI Orders
- **Home table:** fact_orders
- **Purpose:** Orders counted in business KPIs.
- **Notes:** Whole number. Excludes canceled and unavailable.
```dax
KPI Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE())
```

### 3. Items Revenue
- **Home table:** fact_orders
- **Purpose:** Sum of item price on KPI orders.
- **Notes:** Currency (BRL). Order-level total, so no join to items or payments is needed.
```dax
Items Revenue = CALCULATE(SUM(fact_orders[items_revenue]), fact_orders[is_kpi_order] = TRUE())
```

### 4. Freight Total
- **Home table:** fact_orders
- **Purpose:** Freight charged on KPI orders, reported separately from revenue.
- **Notes:** Currency (BRL).
```dax
Freight Total = CALCULATE(SUM(fact_orders[freight_total]), fact_orders[is_kpi_order] = TRUE())
```

### 5. Orders With Items
- **Home table:** fact_orders
- **Purpose:** KPI orders that have at least one item (denominator for average order value).
- **Notes:** Whole number.
```dax
Orders With Items = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE(), fact_orders[items_count] > 0)
```

### 6. Average Order Value
- **Home table:** fact_orders
- **Purpose:** Revenue per KPI order that has items.
- **Notes:** Currency (BRL). Same definition as the SQL view and Excel Summary.
```dax
Average Order Value = DIVIDE([Items Revenue], [Orders With Items])
```

### 7. Items Sold
- **Home table:** fact_orders
- **Purpose:** Number of items on KPI orders.
- **Notes:** Whole number. Sum of items_count.
```dax
Items Sold = CALCULATE(SUM(fact_orders[items_count]), fact_orders[is_kpi_order] = TRUE())
```

### 8. Cancellation Rate %
- **Home table:** fact_orders
- **Purpose:** Share of all orders whose status is canceled.
- **Notes:** Percentage. Denominator is all orders, not KPI orders.
```dax
Cancellation Rate % = DIVIDE(CALCULATE(COUNTROWS(fact_orders), fact_orders[order_status] = "canceled"), [Total Orders (All)])
```

## Time Intelligence

These need `dim_date` marked as the date table on `full_date`.

### 9. Items Revenue LM
- **Home table:** fact_orders
- **Purpose:** Revenue in the previous month.
- **Notes:** Currency (BRL). Blank when the prior month has no dates in the date table.
```dax
Items Revenue LM = CALCULATE([Items Revenue], DATEADD(dim_date[full_date], -1, MONTH))
```

### 10. Revenue MoM %
- **Home table:** fact_orders
- **Purpose:** Month-over-month revenue growth.
- **Notes:** Percentage. Blank if last month is zero or blank.
```dax
Revenue MoM % = DIVIDE([Items Revenue] - [Items Revenue LM], [Items Revenue LM])
```

### 11. Items Revenue PY
- **Home table:** fact_orders
- **Purpose:** Revenue in the same period one year earlier.
- **Notes:** Currency (BRL). Meaningful only where a prior-year period exists in the data.
```dax
Items Revenue PY = CALCULATE([Items Revenue], SAMEPERIODLASTYEAR(dim_date[full_date]))
```

### 12. Revenue YoY %
- **Home table:** fact_orders
- **Purpose:** Year-over-year revenue growth.
- **Notes:** Percentage. The dataset spans about two years, so few periods qualify.
```dax
Revenue YoY % = DIVIDE([Items Revenue] - [Items Revenue PY], [Items Revenue PY])
```

### 13. Items Revenue YTD
- **Home table:** fact_orders
- **Purpose:** Cumulative revenue from January 1 of the selected year.
- **Notes:** Currency (BRL).
```dax
Items Revenue YTD = TOTALYTD([Items Revenue], dim_date[full_date])
```

### 14. Revenue 3M Moving Avg
- **Home table:** fact_orders
- **Purpose:** Average monthly revenue over the 3 months ending at the last selected date.
- **Notes:** Currency (BRL). Divides by 3, so the first two data months are understated and months with no orders count as 0. The Excel version leaves these blank.
```dax
Revenue 3M Moving Avg =
VAR LastDate = MAX(dim_date[full_date])
VAR Window = DATESINPERIOD(dim_date[full_date], LastDate, -3, MONTH)
RETURN DIVIDE(CALCULATE([Items Revenue], Window), 3)
```

## Customers

### 15. Unique Customers
- **Home table:** fact_orders
- **Purpose:** Distinct customers with a KPI order.
- **Notes:** Whole number. Counts customer_unique_id.
```dax
Unique Customers = CALCULATE(DISTINCTCOUNT(fact_orders[customer_unique_id]), fact_orders[is_kpi_order] = TRUE())
```

### 16. Repeat Customers
- **Home table:** fact_orders
- **Purpose:** Customers with 2 or more KPI orders in the current filter context.
- **Notes:** Whole number. With no date slicer it matches the all-time SQL definition. With a date slicer it counts repeats within that period.
```dax
Repeat Customers =
COUNTROWS(
    FILTER(
        ADDCOLUMNS(
            VALUES(fact_orders[customer_unique_id]),
            "KpiOrders", CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE())
        ),
        NOT ISBLANK(fact_orders[customer_unique_id]) && [KpiOrders] > 1
    )
)
```

### 17. Repeat Customer Rate %
- **Home table:** fact_orders
- **Purpose:** Share of customers who ordered more than once.
- **Notes:** Percentage.
```dax
Repeat Customer Rate % = DIVIDE([Repeat Customers], [Unique Customers])
```

### 18. Revenue Per Customer
- **Home table:** fact_orders
- **Purpose:** Observed revenue per customer. This is data, not a lifetime projection.
- **Notes:** Currency (BRL).
```dax
Revenue Per Customer = DIVIDE([Items Revenue], [Unique Customers])
```

### 19. Scored Customers (RFM)
- **Home table:** customer_rfm
- **Purpose:** Customers scored in the RFM table.
- **Notes:** Whole number. The RFM table is a snapshot and does not respond to date slicers.
```dax
Scored Customers (RFM) = DISTINCTCOUNT(customer_rfm[customer_unique_id])
```

### 20. Average Recency Days (RFM)
- **Home table:** customer_rfm
- **Purpose:** Average days from last purchase to the snapshot date.
- **Notes:** Decimal, 1 place.
```dax
Average Recency Days (RFM) = AVERAGE(customer_rfm[recency_days])
```

### 21. RFM Revenue
- **Home table:** customer_rfm
- **Purpose:** Observed revenue of scored customers (the monetary column).
- **Notes:** Currency (BRL).
```dax
RFM Revenue = SUM(customer_rfm[monetary])
```

### 22. RFM Revenue Share %
- **Home table:** customer_rfm
- **Purpose:** Each segment's share of scored-customer revenue.
- **Notes:** Percentage. Use with rfm_segment on the axis.
```dax
RFM Revenue Share % = DIVIDE([RFM Revenue], CALCULATE([RFM Revenue], ALL(customer_rfm[rfm_segment])))
```

## Delivery

### 23. Delivered Orders
- **Home table:** fact_orders
- **Purpose:** KPI orders with both delivered and estimated dates, so lateness is known.
- **Notes:** Whole number. Uses ISBLANK because a delay of 0 days is valid.
```dax
Delivered Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE(), FILTER(fact_orders, NOT ISBLANK(fact_orders[delivery_delay_days])))
```

### 24. On-Time Orders
- **Home table:** fact_orders
- **Purpose:** KPI orders delivered on or before the estimated date (by calendar day).
- **Notes:** Whole number. Compares to TRUE() only, never to BLANK().
```dax
On-Time Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE(), fact_orders[is_delivered_on_time] = TRUE())
```

### 25. On-Time Delivery %
- **Home table:** fact_orders
- **Purpose:** On-time share of delivered KPI orders.
- **Notes:** Percentage.
```dax
On-Time Delivery % = DIVIDE([On-Time Orders], [Delivered Orders])
```

### 26. Late Orders
- **Home table:** fact_orders
- **Purpose:** Delivered KPI orders that arrived after the estimated date.
- **Notes:** Whole number.
```dax
Late Orders = [Delivered Orders] - [On-Time Orders]
```

### 27. Average Delivery Days
- **Home table:** fact_orders
- **Purpose:** Average days from purchase to customer delivery.
- **Notes:** Decimal, 1 place. AVERAGE ignores undelivered orders.
```dax
Average Delivery Days = CALCULATE(AVERAGE(fact_orders[delivery_days]), fact_orders[is_kpi_order] = TRUE())
```

### 28. Average Delay Days
- **Home table:** fact_orders
- **Purpose:** Average of delivered date minus estimated date. Positive means late.
- **Notes:** Decimal, 1 place.
```dax
Average Delay Days = CALCULATE(AVERAGE(fact_orders[delivery_delay_days]), fact_orders[is_kpi_order] = TRUE())
```

## Reviews

### 29. Average Review Score
- **Home table:** fact_orders
- **Purpose:** Mean review score per order (one score per order by the Module 4 rule).
- **Notes:** Decimal, 2 places.
```dax
Average Review Score = CALCULATE(AVERAGE(fact_orders[review_score]), fact_orders[is_kpi_order] = TRUE())
```

### 30. Reviewed Orders
- **Home table:** fact_orders
- **Purpose:** KPI orders that have a review score.
- **Notes:** Whole number.
```dax
Reviewed Orders = CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE(), FILTER(fact_orders, NOT ISBLANK(fact_orders[review_score])))
```

### 31. Low Review Share %
- **Home table:** fact_orders
- **Purpose:** Share of reviewed orders scoring 1 or 2.
- **Notes:** Percentage. The explicit lower bound stops blank scores being treated as 0.
```dax
Low Review Share % = DIVIDE(CALCULATE(COUNTROWS(fact_orders), fact_orders[is_kpi_order] = TRUE(), fact_orders[review_score] >= 1, fact_orders[review_score] <= 2), [Reviewed Orders])
```

## Products and Sellers

### 32. Item Revenue
- **Home table:** fact_order_items
- **Purpose:** Item price on KPI orders at item grain, for product and category views.
- **Notes:** Currency (BRL). Equals Items Revenue when no product filter is applied.
```dax
Item Revenue = CALCULATE(SUM(fact_order_items[price]), fact_order_items[is_kpi_order] = TRUE())
```

### 33. Category Orders
- **Home table:** fact_order_items
- **Purpose:** Distinct KPI orders containing the selected products or categories.
- **Notes:** Whole number. Distinct count, so multi-item orders are counted once.
```dax
Category Orders = CALCULATE(DISTINCTCOUNT(fact_order_items[order_id]), fact_order_items[is_kpi_order] = TRUE())
```

### 34. Average Item Price
- **Home table:** fact_order_items
- **Purpose:** Mean price per item sold.
- **Notes:** Currency (BRL).
```dax
Average Item Price = DIVIDE([Item Revenue], CALCULATE(COUNTROWS(fact_order_items), fact_order_items[is_kpi_order] = TRUE()))
```

### 35. Item Revenue Share %
- **Home table:** fact_order_items
- **Purpose:** Each category's share of revenue in the current date and customer context.
- **Notes:** Percentage. ALL(dim_products) removes only product and category filters.
```dax
Item Revenue Share % = DIVIDE([Item Revenue], CALCULATE([Item Revenue], ALL(dim_products)))
```

### 36. Active Sellers
- **Home table:** fact_order_items
- **Purpose:** Distinct sellers with KPI items.
- **Notes:** Whole number.
```dax
Active Sellers = CALCULATE(DISTINCTCOUNT(fact_order_items[seller_id]), fact_order_items[is_kpi_order] = TRUE())
```

## Payments

### 37. Payment Value
- **Home table:** fact_payments
- **Purpose:** Payment totals on KPI orders. A reconciliation figure, never added to revenue.
- **Notes:** Currency (BRL). The KPI filter comes from fact_orders through the relationship.
```dax
Payment Value = CALCULATE(SUM(fact_payments[payment_value]), fact_orders[is_kpi_order] = TRUE())
```

### 38. Average Installments
- **Home table:** fact_payments
- **Purpose:** Mean installments per payment row on KPI orders.
- **Notes:** Decimal, 2 places.
```dax
Average Installments = CALCULATE(AVERAGE(fact_payments[payment_installments]), fact_orders[is_kpi_order] = TRUE())
```

## Forecast and Anomalies

### 39. Forecast Revenue
- **Home table:** sales_forecast
- **Purpose:** Model-forecast monthly revenue. This is model output, not observed data.
- **Notes:** Currency (BRL). Label it as a forecast on every visual. The table has no relationship to dim_date.
```dax
Forecast Revenue = CALCULATE(SUM(sales_forecast[value]), sales_forecast[kind] = "forecast")
```

### 40. Actual Revenue (Forecast Table)
- **Home table:** sales_forecast
- **Purpose:** Actual monthly revenue as used to fit the model, for the forecast chart.
- **Notes:** Currency (BRL). Partial first and last months were excluded when the table was built.
```dax
Actual Revenue (Forecast Table) = CALCULATE(SUM(sales_forecast[value]), sales_forecast[kind] = "actual")
```

### 41. Anomaly Days (Orders)
- **Home table:** daily_anomalies
- **Purpose:** Days flagged as statistical outliers in daily order counts.
- **Notes:** Whole number. A flag is not an explanation; check each date before assigning a cause.
```dax
Anomaly Days (Orders) = CALCULATE(COUNTROWS(daily_anomalies), daily_anomalies[is_anomaly_orders] = TRUE())
```