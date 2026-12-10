-- ANALYTICS layer: business views shared by Power BI and Streamlit.
-- Revenue = sum of item price (freight reported separately).
-- KPI orders = core.fact_orders.is_kpi_order (not canceled/unavailable).

DROP VIEW IF EXISTS analytics.v_executive_kpis;
CREATE VIEW analytics.v_executive_kpis AS
SELECT
    count(*)                                                          AS total_orders,
    count(*) FILTER (WHERE is_kpi_order)                              AS kpi_orders,
    count(DISTINCT customer_unique_id) FILTER (WHERE is_kpi_order)    AS unique_customers,
    sum(items_revenue) FILTER (WHERE is_kpi_order)                    AS items_revenue,
    sum(freight_total) FILTER (WHERE is_kpi_order)                    AS freight_total,
    round(sum(items_revenue) FILTER (WHERE is_kpi_order AND items_count > 0)
          / NULLIF(count(*) FILTER (WHERE is_kpi_order AND items_count > 0), 0), 2)
                                                                      AS avg_order_value,
    round(avg(review_score) FILTER (WHERE is_kpi_order), 2)           AS avg_review_score,
    round(100.0 * count(*) FILTER (WHERE is_kpi_order AND is_delivered_on_time)
          / NULLIF(count(*) FILTER (WHERE is_kpi_order AND is_delivered_on_time IS NOT NULL), 0), 2)
                                                                      AS on_time_delivery_pct,
    min(order_purchase_timestamp)::date                               AS first_order_date,
    max(order_purchase_timestamp)::date                               AS last_order_date
FROM core.fact_orders;

DROP VIEW IF EXISTS analytics.v_order_status_summary;
CREATE VIEW analytics.v_order_status_summary AS
SELECT
    order_status,
    is_kpi_order,
    count(*)                                                          AS orders,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2)                AS pct_of_orders
FROM core.fact_orders
GROUP BY order_status, is_kpi_order;

DROP VIEW IF EXISTS analytics.v_monthly_sales;
CREATE VIEW analytics.v_monthly_sales AS
SELECT
    to_char(order_purchase_timestamp, 'YYYY-MM')                      AS year_month,
    date_trunc('month', order_purchase_timestamp)::date               AS month_start,
    count(*)                                                          AS orders,
    count(DISTINCT customer_unique_id)                                AS unique_customers,
    sum(items_revenue)                                                AS items_revenue,
    sum(freight_total)                                                AS freight_total,
    round(sum(items_revenue) FILTER (WHERE items_count > 0)
          / NULLIF(count(*) FILTER (WHERE items_count > 0), 0), 2)    AS avg_order_value
FROM core.fact_orders
WHERE is_kpi_order AND order_purchase_timestamp IS NOT NULL
GROUP BY 1, 2;

DROP VIEW IF EXISTS analytics.v_sales_by_category;
CREATE VIEW analytics.v_sales_by_category AS
SELECT
    COALESCE(p.product_category, 'unknown')                           AS product_category,
    count(DISTINCT i.order_id)                                        AS orders,
    count(*)                                                          AS items_sold,
    sum(i.price)                                                      AS items_revenue,
    sum(i.freight_value)                                              AS freight_total,
    round(avg(i.price), 2)                                            AS avg_item_price
FROM core.fact_order_items i
LEFT JOIN core.dim_products p ON p.product_id = i.product_id
WHERE i.is_kpi_order
GROUP BY 1;

DROP VIEW IF EXISTS analytics.v_sales_by_state;
CREATE VIEW analytics.v_sales_by_state AS
SELECT
    COALESCE(c.customer_state, 'unknown')                             AS customer_state,
    count(*)                                                          AS orders,
    count(DISTINCT o.customer_unique_id)                              AS unique_customers,
    sum(o.items_revenue)                                              AS items_revenue,
    sum(o.freight_total)                                              AS freight_total
FROM core.fact_orders o
LEFT JOIN core.dim_customers c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_kpi_order
GROUP BY 1;

DROP VIEW IF EXISTS analytics.v_payment_mix;
CREATE VIEW analytics.v_payment_mix AS
SELECT
    p.payment_type,
    count(*)                                                          AS payment_rows,
    count(DISTINCT p.order_id)                                        AS orders,
    sum(p.payment_value)                                              AS payment_value,
    round(avg(p.payment_installments), 2)                             AS avg_installments
FROM core.fact_payments p
JOIN core.fact_orders o ON o.order_id = p.order_id
WHERE o.is_kpi_order
GROUP BY p.payment_type;

-- One row per customer_unique_id. Base for RFM, cohorts and CLV (Module 8).
DROP VIEW IF EXISTS analytics.v_customer_orders;
CREATE VIEW analytics.v_customer_orders AS
SELECT
    customer_unique_id,
    count(*)                                                          AS orders,
    min(order_purchase_timestamp)                                     AS first_purchase,
    max(order_purchase_timestamp)                                     AS last_purchase,
    sum(items_revenue)                                                AS items_revenue,
    count(*) > 1                                                      AS is_repeat_customer
FROM core.fact_orders
WHERE is_kpi_order AND customer_unique_id IS NOT NULL
GROUP BY customer_unique_id;

DROP VIEW IF EXISTS analytics.v_delivery_monthly;
CREATE VIEW analytics.v_delivery_monthly AS
SELECT
    to_char(order_purchase_timestamp, 'YYYY-MM')                      AS year_month,
    count(*)                                                          AS delivered_orders,
    round(avg(delivery_days), 2)                                      AS avg_delivery_days,
    round(avg(delivery_delay_days), 2)                                AS avg_delay_days,
    round(100.0 * count(*) FILTER (WHERE is_delivered_on_time) / count(*), 2)
                                                                      AS on_time_pct
FROM core.fact_orders
WHERE is_kpi_order
  AND order_delivered_customer_date IS NOT NULL
  AND is_delivered_on_time IS NOT NULL
GROUP BY 1;

DROP VIEW IF EXISTS analytics.v_delivery_by_state;
CREATE VIEW analytics.v_delivery_by_state AS
SELECT
    COALESCE(c.customer_state, 'unknown')                             AS customer_state,
    count(*)                                                          AS delivered_orders,
    round(avg(o.delivery_days), 2)                                    AS avg_delivery_days,
    round(avg(o.delivery_delay_days), 2)                              AS avg_delay_days,
    round(100.0 * count(*) FILTER (WHERE o.is_delivered_on_time) / count(*), 2)
                                                                      AS on_time_pct
FROM core.fact_orders o
LEFT JOIN core.dim_customers c ON c.customer_unique_id = o.customer_unique_id
WHERE o.is_kpi_order
  AND o.order_delivered_customer_date IS NOT NULL
  AND o.is_delivered_on_time IS NOT NULL
GROUP BY 1;

DROP VIEW IF EXISTS analytics.v_review_distribution;
CREATE VIEW analytics.v_review_distribution AS
SELECT
    review_score,
    count(*)                                                          AS orders,
    round(100.0 * count(*) / sum(count(*)) OVER (), 2)                AS pct_of_reviewed_orders
FROM core.fact_orders
WHERE is_kpi_order AND review_score IS NOT NULL
GROUP BY review_score;

-- Review score vs delivery lateness (input for hypothesis tests in Module 7).
DROP VIEW IF EXISTS analytics.v_review_by_delivery_status;
CREATE VIEW analytics.v_review_by_delivery_status AS
SELECT
    CASE WHEN is_delivered_on_time THEN 'on_time' ELSE 'late' END     AS delivery_status,
    count(*)                                                          AS orders,
    round(avg(review_score), 3)                                       AS avg_review_score
FROM core.fact_orders
WHERE is_kpi_order AND review_score IS NOT NULL AND is_delivered_on_time IS NOT NULL
GROUP BY 1;

-- Seller review average uses distinct (seller, order) pairs so an order
-- with several items from one seller is counted once.
DROP VIEW IF EXISTS analytics.v_seller_performance;
CREATE VIEW analytics.v_seller_performance AS
WITH seller_items AS (
    SELECT seller_id,
           count(DISTINCT order_id) AS orders,
           count(*)                 AS items_sold,
           sum(price)               AS items_revenue
    FROM core.fact_order_items
    WHERE is_kpi_order
    GROUP BY seller_id
),
seller_reviews AS (
    SELECT s.seller_id, avg(o.review_score) AS avg_review_score
    FROM (SELECT DISTINCT seller_id, order_id
          FROM core.fact_order_items WHERE is_kpi_order) s
    JOIN core.fact_orders o ON o.order_id = s.order_id
    WHERE o.review_score IS NOT NULL
    GROUP BY s.seller_id
)
SELECT
    si.seller_id,
    sd.seller_state,
    si.orders,
    si.items_sold,
    si.items_revenue,
    round(sr.avg_review_score, 2)                                     AS avg_review_score
FROM seller_items si
LEFT JOIN core.dim_sellers sd ON sd.seller_id = si.seller_id
LEFT JOIN seller_reviews sr   ON sr.seller_id = si.seller_id;

DROP VIEW IF EXISTS analytics.v_marketing_funnel_summary;
CREATE VIEW analytics.v_marketing_funnel_summary AS
SELECT
    COALESCE(origin, 'unknown')                                       AS origin,
    count(*)                                                          AS mqls,
    count(*) FILTER (WHERE is_won)                                    AS won_deals,
    round(100.0 * count(*) FILTER (WHERE is_won) / count(*), 2)       AS conversion_pct,
    round(avg(days_to_close) FILTER (WHERE is_won), 1)                AS avg_days_to_close
FROM core.fact_marketing_funnel
GROUP BY 1;