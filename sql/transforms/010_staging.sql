-- STAGING layer: typed, trimmed, deduplicated tables built from raw.
-- Full rebuild on every run. Source column names are kept, except the
-- two "lenght" typos, which are corrected to "length".

-- ---------- customers ----------
DROP TABLE IF EXISTS staging.stg_customers;
CREATE TABLE staging.stg_customers AS
SELECT DISTINCT ON (customer_id)
    trim(customer_id)                       AS customer_id,
    trim(customer_unique_id)                AS customer_unique_id,
    trim(customer_zip_code_prefix)          AS customer_zip_code_prefix,
    lower(trim(customer_city))              AS customer_city,
    upper(trim(customer_state))             AS customer_state
FROM raw.olist_customers
WHERE customer_id IS NOT NULL
ORDER BY customer_id, _loaded_at DESC;
ALTER TABLE staging.stg_customers ADD PRIMARY KEY (customer_id);

-- ---------- geolocation (one row per zip prefix) ----------
DROP TABLE IF EXISTS staging.stg_geolocation;
CREATE TABLE staging.stg_geolocation AS
SELECT
    trim(geolocation_zip_code_prefix)                                   AS geolocation_zip_code_prefix,
    avg(NULLIF(trim(geolocation_lat), '')::double precision)            AS geolocation_lat,
    avg(NULLIF(trim(geolocation_lng), '')::double precision)            AS geolocation_lng,
    mode() WITHIN GROUP (ORDER BY lower(trim(geolocation_city)))        AS geolocation_city,
    mode() WITHIN GROUP (ORDER BY upper(trim(geolocation_state)))       AS geolocation_state,
    count(*)                                                            AS source_row_count
FROM raw.olist_geolocation
WHERE geolocation_zip_code_prefix IS NOT NULL
GROUP BY trim(geolocation_zip_code_prefix);
ALTER TABLE staging.stg_geolocation ADD PRIMARY KEY (geolocation_zip_code_prefix);

-- ---------- orders ----------
DROP TABLE IF EXISTS staging.stg_orders;
CREATE TABLE staging.stg_orders AS
SELECT DISTINCT ON (order_id)
    trim(order_id)                                                   AS order_id,
    trim(customer_id)                                                AS customer_id,
    lower(trim(order_status))                                        AS order_status,
    NULLIF(trim(order_purchase_timestamp), '')::timestamp            AS order_purchase_timestamp,
    NULLIF(trim(order_approved_at), '')::timestamp                   AS order_approved_at,
    NULLIF(trim(order_delivered_carrier_date), '')::timestamp        AS order_delivered_carrier_date,
    NULLIF(trim(order_delivered_customer_date), '')::timestamp       AS order_delivered_customer_date,
    NULLIF(trim(order_estimated_delivery_date), '')::timestamp       AS order_estimated_delivery_date
FROM raw.olist_orders
WHERE order_id IS NOT NULL
ORDER BY order_id, _loaded_at DESC;
ALTER TABLE staging.stg_orders ADD PRIMARY KEY (order_id);

-- ---------- order items ----------
DROP TABLE IF EXISTS staging.stg_order_items;
CREATE TABLE staging.stg_order_items AS
SELECT DISTINCT ON (order_id, order_item_id)
    trim(order_id)                                                   AS order_id,
    trim(order_item_id)::integer                                     AS order_item_id,
    trim(product_id)                                                 AS product_id,
    trim(seller_id)                                                  AS seller_id,
    NULLIF(trim(shipping_limit_date), '')::timestamp                 AS shipping_limit_date,
    NULLIF(trim(price), '')::numeric(12,2)                           AS price,
    NULLIF(trim(freight_value), '')::numeric(12,2)                   AS freight_value
FROM raw.olist_order_items
WHERE order_id IS NOT NULL AND order_item_id IS NOT NULL
ORDER BY order_id, trim(order_item_id)::integer, _loaded_at DESC;
ALTER TABLE staging.stg_order_items ADD PRIMARY KEY (order_id, order_item_id);

-- ---------- order payments ----------
DROP TABLE IF EXISTS staging.stg_order_payments;
CREATE TABLE staging.stg_order_payments AS
SELECT DISTINCT ON (order_id, payment_sequential)
    trim(order_id)                                                   AS order_id,
    trim(payment_sequential)::integer                                AS payment_sequential,
    lower(trim(payment_type))                                        AS payment_type,
    NULLIF(trim(payment_installments), '')::integer                  AS payment_installments,
    NULLIF(trim(payment_value), '')::numeric(12,2)                   AS payment_value
FROM raw.olist_order_payments
WHERE order_id IS NOT NULL AND payment_sequential IS NOT NULL
ORDER BY order_id, trim(payment_sequential)::integer, _loaded_at DESC;
ALTER TABLE staging.stg_order_payments ADD PRIMARY KEY (order_id, payment_sequential);

-- ---------- order reviews ----------
-- review_id can repeat across orders, so the key is (review_id, order_id).
DROP TABLE IF EXISTS staging.stg_order_reviews;
CREATE TABLE staging.stg_order_reviews AS
SELECT DISTINCT ON (review_id, order_id)
    trim(review_id)                                                  AS review_id,
    trim(order_id)                                                   AS order_id,
    NULLIF(trim(review_score), '')::smallint                         AS review_score,
    NULLIF(trim(review_comment_title), '')                           AS review_comment_title,
    NULLIF(trim(review_comment_message), '')                         AS review_comment_message,
    NULLIF(trim(review_creation_date), '')::timestamp                AS review_creation_date,
    NULLIF(trim(review_answer_timestamp), '')::timestamp             AS review_answer_timestamp
FROM raw.olist_order_reviews
WHERE review_id IS NOT NULL AND order_id IS NOT NULL
ORDER BY review_id, order_id,
         NULLIF(trim(review_answer_timestamp), '')::timestamp DESC NULLS LAST,
         _loaded_at DESC;
ALTER TABLE staging.stg_order_reviews ADD PRIMARY KEY (review_id, order_id);

-- ---------- products (typo columns renamed) ----------
DROP TABLE IF EXISTS staging.stg_products;
CREATE TABLE staging.stg_products AS
SELECT DISTINCT ON (product_id)
    trim(product_id)                                                 AS product_id,
    NULLIF(trim(product_category_name), '')                          AS product_category_name,
    NULLIF(trim(product_name_lenght), '')::numeric::integer          AS product_name_length,
    NULLIF(trim(product_description_lenght), '')::numeric::integer   AS product_description_length,
    NULLIF(trim(product_photos_qty), '')::numeric::integer           AS product_photos_qty,
    NULLIF(trim(product_weight_g), '')::numeric                      AS product_weight_g,
    NULLIF(trim(product_length_cm), '')::numeric                     AS product_length_cm,
    NULLIF(trim(product_height_cm), '')::numeric                     AS product_height_cm,
    NULLIF(trim(product_width_cm), '')::numeric                      AS product_width_cm
FROM raw.olist_products
WHERE product_id IS NOT NULL
ORDER BY product_id, _loaded_at DESC;
ALTER TABLE staging.stg_products ADD PRIMARY KEY (product_id);

-- ---------- sellers ----------
DROP TABLE IF EXISTS staging.stg_sellers;
CREATE TABLE staging.stg_sellers AS
SELECT DISTINCT ON (seller_id)
    trim(seller_id)                       AS seller_id,
    trim(seller_zip_code_prefix)          AS seller_zip_code_prefix,
    lower(trim(seller_city))              AS seller_city,
    upper(trim(seller_state))             AS seller_state
FROM raw.olist_sellers
WHERE seller_id IS NOT NULL
ORDER BY seller_id, _loaded_at DESC;
ALTER TABLE staging.stg_sellers ADD PRIMARY KEY (seller_id);

-- ---------- category translation ----------
DROP TABLE IF EXISTS staging.stg_product_category_name_translation;
CREATE TABLE staging.stg_product_category_name_translation AS
SELECT DISTINCT ON (product_category_name)
    trim(product_category_name)           AS product_category_name,
    trim(product_category_name_english)   AS product_category_name_english
FROM raw.product_category_name_translation
WHERE product_category_name IS NOT NULL
ORDER BY product_category_name, _loaded_at DESC;
ALTER TABLE staging.stg_product_category_name_translation ADD PRIMARY KEY (product_category_name);

-- ---------- marketing qualified leads ----------
DROP TABLE IF EXISTS staging.stg_marketing_qualified_leads;
CREATE TABLE staging.stg_marketing_qualified_leads AS
SELECT DISTINCT ON (mql_id)
    trim(mql_id)                                                     AS mql_id,
    NULLIF(trim(first_contact_date), '')::date                       AS first_contact_date,
    NULLIF(trim(landing_page_id), '')                                AS landing_page_id,
    NULLIF(trim(origin), '')                                         AS origin
FROM raw.olist_marketing_qualified_leads
WHERE mql_id IS NOT NULL
ORDER BY mql_id, _loaded_at DESC;
ALTER TABLE staging.stg_marketing_qualified_leads ADD PRIMARY KEY (mql_id);

-- ---------- closed deals ----------
DROP TABLE IF EXISTS staging.stg_closed_deals;
CREATE TABLE staging.stg_closed_deals AS
SELECT DISTINCT ON (mql_id)
    trim(mql_id)                                                     AS mql_id,
    NULLIF(trim(seller_id), '')                                      AS seller_id,
    NULLIF(trim(sdr_id), '')                                         AS sdr_id,
    NULLIF(trim(sr_id), '')                                          AS sr_id,
    NULLIF(trim(won_date), '')::timestamp                            AS won_date,
    NULLIF(trim(business_segment), '')                               AS business_segment,
    NULLIF(trim(lead_type), '')                                      AS lead_type,
    NULLIF(trim(lead_behaviour_profile), '')                         AS lead_behaviour_profile,
    NULLIF(trim(has_company), '')                                    AS has_company,
    NULLIF(trim(has_gtin), '')                                       AS has_gtin,
    NULLIF(trim(average_stock), '')                                  AS average_stock,
    NULLIF(trim(business_type), '')                                  AS business_type,
    NULLIF(trim(declared_product_catalog_size), '')::numeric         AS declared_product_catalog_size,
    NULLIF(trim(declared_monthly_revenue), '')::numeric              AS declared_monthly_revenue
FROM raw.olist_closed_deals
WHERE mql_id IS NOT NULL
ORDER BY mql_id, _loaded_at DESC;
ALTER TABLE staging.stg_closed_deals ADD PRIMARY KEY (mql_id);