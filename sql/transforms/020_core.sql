-- CORE layer: star schema built from staging. Full rebuild on every run.

-- ---------- dim_date ----------
DROP TABLE IF EXISTS core.dim_date CASCADE;
CREATE TABLE core.dim_date AS
WITH bounds AS (
    SELECT min(d) AS min_d, max(d) AS max_d
    FROM (
        SELECT order_purchase_timestamp::date      AS d FROM staging.stg_orders
        UNION ALL
        SELECT order_delivered_customer_date::date AS d FROM staging.stg_orders
        UNION ALL
        SELECT order_estimated_delivery_date::date AS d FROM staging.stg_orders
    ) x
)
SELECT
    to_char(g::date, 'YYYYMMDD')::integer          AS date_key,
    g::date                                        AS full_date,
    extract(year FROM g)::integer                  AS year,
    extract(quarter FROM g)::integer               AS quarter,
    extract(month FROM g)::integer                 AS month_num,
    trim(to_char(g, 'Month'))                      AS month_name,
    extract(day FROM g)::integer                   AS day_of_month,
    extract(isodow FROM g)::integer                AS iso_day_of_week,
    trim(to_char(g, 'Day'))                        AS day_name,
    extract(isodow FROM g) IN (6, 7)               AS is_weekend,
    to_char(g, 'YYYY-MM')                          AS year_month
FROM bounds,
     generate_series(bounds.min_d::timestamp, bounds.max_d::timestamp, interval '1 day') AS g;
ALTER TABLE core.dim_date ADD PRIMARY KEY (date_key);

-- ---------- dim_customers (one row per customer_unique_id) ----------
-- Location comes from the customer's most recent order.
DROP TABLE IF EXISTS core.dim_customers CASCADE;
CREATE TABLE core.dim_customers AS
SELECT DISTINCT ON (c.customer_unique_id)
    c.customer_unique_id,
    c.customer_id                AS latest_customer_id,
    c.customer_zip_code_prefix,
    c.customer_city,
    c.customer_state
FROM staging.stg_customers c
LEFT JOIN staging.stg_orders o ON o.customer_id = c.customer_id
WHERE c.customer_unique_id IS NOT NULL
ORDER BY c.customer_unique_id, o.order_purchase_timestamp DESC NULLS LAST, c.customer_id;
ALTER TABLE core.dim_customers ADD PRIMARY KEY (customer_unique_id);

-- ---------- dim_products ----------
-- product_category = English name, else Portuguese name, else 'unknown'.
DROP TABLE IF EXISTS core.dim_products CASCADE;
CREATE TABLE core.dim_products AS
SELECT
    p.product_id,
    p.product_category_name,
    t.product_category_name_english,
    COALESCE(t.product_category_name_english, p.product_category_name, 'unknown') AS product_category,
    p.product_name_length,
    p.product_description_length,
    p.product_photos_qty,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm
FROM staging.stg_products p
LEFT JOIN staging.stg_product_category_name_translation t
       ON t.product_category_name = p.product_category_name;
ALTER TABLE core.dim_products ADD PRIMARY KEY (product_id);

-- ---------- dim_sellers ----------
DROP TABLE IF EXISTS core.dim_sellers CASCADE;
CREATE TABLE core.dim_sellers AS
SELECT seller_id, seller_zip_code_prefix, seller_city, seller_state
FROM staging.stg_sellers;
ALTER TABLE core.dim_sellers ADD PRIMARY KEY (seller_id);

-- ---------- dim_geolocation ----------
DROP TABLE IF EXISTS core.dim_geolocation CASCADE;
CREATE TABLE core.dim_geolocation AS
SELECT geolocation_zip_code_prefix, geolocation_lat, geolocation_lng,
       geolocation_city, geolocation_state
FROM staging.stg_geolocation;
ALTER TABLE core.dim_geolocation ADD PRIMARY KEY (geolocation_zip_code_prefix);

-- ---------- fact_orders (grain: order_id) ----------
DROP TABLE IF EXISTS core.fact_orders CASCADE;
CREATE TABLE core.fact_orders AS
WITH items AS (
    SELECT order_id,
           count(*)           AS items_count,
           sum(price)         AS items_revenue,
           sum(freight_value) AS freight_total
    FROM staging.stg_order_items
    GROUP BY order_id
),
pay AS (
    SELECT order_id,
           count(*)           AS payment_count,
           sum(payment_value) AS payment_total
    FROM staging.stg_order_payments
    GROUP BY order_id
),
rev AS (
    SELECT DISTINCT ON (order_id) order_id, review_score
    FROM staging.stg_order_reviews
    ORDER BY order_id,
             review_answer_timestamp DESC NULLS LAST,
             review_creation_date DESC NULLS LAST,
             review_id
)
SELECT
    o.order_id,
    o.customer_id,
    c.customer_unique_id,
    o.order_status,
    o.order_status NOT IN ('canceled', 'unavailable')              AS is_kpi_order,
    o.order_purchase_timestamp,
    o.order_approved_at,
    o.order_delivered_carrier_date,
    o.order_delivered_customer_date,
    o.order_estimated_delivery_date,
    to_char(o.order_purchase_timestamp, 'YYYYMMDD')::integer       AS purchase_date_key,
    COALESCE(i.items_count, 0)                                     AS items_count,
    COALESCE(i.items_revenue, 0)                                   AS items_revenue,
    COALESCE(i.freight_total, 0)                                   AS freight_total,
    COALESCE(p.payment_count, 0)                                   AS payment_count,
    COALESCE(p.payment_total, 0)                                   AS payment_total,
    r.review_score,
    CASE WHEN o.order_delivered_customer_date IS NOT NULL
              AND o.order_purchase_timestamp IS NOT NULL
         THEN round(extract(epoch FROM (o.order_delivered_customer_date
                                        - o.order_purchase_timestamp)) / 86400.0, 2)
    END                                                            AS delivery_days,
    CASE WHEN o.order_delivered_customer_date IS NOT NULL
              AND o.order_estimated_delivery_date IS NOT NULL
         THEN o.order_delivered_customer_date::date
              - o.order_estimated_delivery_date::date
    END                                                            AS delivery_delay_days,
    CASE WHEN o.order_delivered_customer_date IS NOT NULL
              AND o.order_estimated_delivery_date IS NOT NULL
         THEN o.order_delivered_customer_date::date
              <= o.order_estimated_delivery_date::date
    END                                                            AS is_delivered_on_time
FROM staging.stg_orders o
LEFT JOIN staging.stg_customers c ON c.customer_id = o.customer_id
LEFT JOIN items i ON i.order_id = o.order_id
LEFT JOIN pay   p ON p.order_id = o.order_id
LEFT JOIN rev   r ON r.order_id = o.order_id;
ALTER TABLE core.fact_orders ADD PRIMARY KEY (order_id);

-- ---------- fact_order_items (grain: order_id + order_item_id) ----------
DROP TABLE IF EXISTS core.fact_order_items CASCADE;
CREATE TABLE core.fact_order_items AS
SELECT
    i.order_id,
    i.order_item_id,
    i.product_id,
    i.seller_id,
    i.shipping_limit_date,
    i.price,
    i.freight_value,
    i.price + COALESCE(i.freight_value, 0)                          AS item_total,
    o.order_status,
    o.order_status NOT IN ('canceled', 'unavailable')               AS is_kpi_order,
    to_char(o.order_purchase_timestamp, 'YYYYMMDD')::integer        AS purchase_date_key
FROM staging.stg_order_items i
LEFT JOIN staging.stg_orders o ON o.order_id = i.order_id;
ALTER TABLE core.fact_order_items ADD PRIMARY KEY (order_id, order_item_id);

-- ---------- fact_payments (grain: order_id + payment_sequential) ----------
DROP TABLE IF EXISTS core.fact_payments CASCADE;
CREATE TABLE core.fact_payments AS
SELECT order_id, payment_sequential, payment_type, payment_installments, payment_value
FROM staging.stg_order_payments;
ALTER TABLE core.fact_payments ADD PRIMARY KEY (order_id, payment_sequential);

-- ---------- fact_reviews (grain: review_id + order_id) ----------
DROP TABLE IF EXISTS core.fact_reviews CASCADE;
CREATE TABLE core.fact_reviews AS
SELECT review_id, order_id, review_score, review_comment_title,
       review_comment_message, review_creation_date, review_answer_timestamp
FROM staging.stg_order_reviews;
ALTER TABLE core.fact_reviews ADD PRIMARY KEY (review_id, order_id);

-- ---------- fact_marketing_funnel (grain: mql_id) ----------
DROP TABLE IF EXISTS core.fact_marketing_funnel CASCADE;
CREATE TABLE core.fact_marketing_funnel AS
SELECT
    l.mql_id,
    l.first_contact_date,
    l.landing_page_id,
    l.origin,
    d.seller_id,
    d.won_date,
    d.business_segment,
    d.lead_type,
    d.lead_behaviour_profile,
    d.business_type,
    d.declared_product_catalog_size,
    d.declared_monthly_revenue,
    (d.mql_id IS NOT NULL)                                          AS is_won,
    CASE WHEN d.won_date IS NOT NULL AND l.first_contact_date IS NOT NULL
         THEN d.won_date::date - l.first_contact_date
    END                                                             AS days_to_close
FROM staging.stg_marketing_qualified_leads l
LEFT JOIN staging.stg_closed_deals d ON d.mql_id = l.mql_id;
ALTER TABLE core.fact_marketing_funnel ADD PRIMARY KEY (mql_id);