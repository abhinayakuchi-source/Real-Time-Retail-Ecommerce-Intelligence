-- Cohort retention: customers grouped by the month of their first KPI purchase.
-- month_index 0 = acquisition month. Uses customer_unique_id, never customer_id.
DROP VIEW IF EXISTS analytics.v_cohort_retention;
CREATE VIEW analytics.v_cohort_retention AS
WITH purchases AS (
    SELECT DISTINCT
           customer_unique_id,
           date_trunc('month', order_purchase_timestamp)::date AS activity_month
    FROM core.fact_orders
    WHERE is_kpi_order
      AND customer_unique_id IS NOT NULL
      AND order_purchase_timestamp IS NOT NULL
),
firsts AS (
    SELECT customer_unique_id, min(activity_month) AS cohort_month
    FROM purchases
    GROUP BY customer_unique_id
),
activity AS (
    SELECT f.cohort_month,
           ((extract(year FROM p.activity_month) - extract(year FROM f.cohort_month)) * 12
            + extract(month FROM p.activity_month) - extract(month FROM f.cohort_month))::integer
               AS month_index,
           count(*) AS active_customers
    FROM purchases p
    JOIN firsts f USING (customer_unique_id)
    GROUP BY 1, 2
)
SELECT
    cohort_month,
    month_index,
    active_customers,
    max(active_customers) FILTER (WHERE month_index = 0)
        OVER (PARTITION BY cohort_month)                                AS cohort_size,
    round(100.0 * active_customers
          / max(active_customers) FILTER (WHERE month_index = 0)
                OVER (PARTITION BY cohort_month), 2)                    AS retention_pct
FROM activity;