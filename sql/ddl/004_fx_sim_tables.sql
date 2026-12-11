-- External FX rates (NOT Olist data) and simulated orders (NOT real data).

CREATE TABLE IF NOT EXISTS core.fx_rates (
    rate_date      DATE          NOT NULL,
    base_currency  CHAR(3)       NOT NULL,
    quote_currency CHAR(3)       NOT NULL,
    rate           NUMERIC(18,8) NOT NULL CHECK (rate > 0),
    source         TEXT          NOT NULL DEFAULT 'frankfurter.dev (ECB reference rates), external',
    fetched_at     TIMESTAMPTZ   NOT NULL DEFAULT now(),
    PRIMARY KEY (rate_date, base_currency, quote_currency)
);

CREATE TABLE IF NOT EXISTS sim.orders_simulated (
    order_id                 TEXT PRIMARY KEY,
    customer_unique_id       TEXT          NOT NULL,
    order_status             TEXT          NOT NULL DEFAULT 'created',
    order_purchase_timestamp TIMESTAMPTZ   NOT NULL,
    items_count              INTEGER       NOT NULL,
    items_revenue            NUMERIC(12,2) NOT NULL,
    freight_total            NUMERIC(12,2) NOT NULL,
    payment_type             TEXT          NOT NULL,
    payment_value            NUMERIC(12,2) NOT NULL,
    is_simulated             BOOLEAN       NOT NULL DEFAULT TRUE CHECK (is_simulated),
    batch_id                 TEXT          NOT NULL,
    generated_at             TIMESTAMPTZ   NOT NULL DEFAULT now()
);

CREATE TABLE IF NOT EXISTS sim.order_items_simulated (
    order_id      TEXT          NOT NULL REFERENCES sim.orders_simulated (order_id),
    order_item_id INTEGER       NOT NULL,
    product_id    TEXT          NOT NULL,
    seller_id     TEXT          NOT NULL,
    price         NUMERIC(12,2) NOT NULL,
    freight_value NUMERIC(12,2) NOT NULL,
    is_simulated  BOOLEAN       NOT NULL DEFAULT TRUE CHECK (is_simulated),
    PRIMARY KEY (order_id, order_item_id)
);

CREATE INDEX IF NOT EXISTS idx_sim_orders_ts
    ON sim.orders_simulated (order_purchase_timestamp);