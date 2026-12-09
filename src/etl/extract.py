"""Source file registry: which CSV feeds which raw table."""
from __future__ import annotations

from pathlib import Path
from typing import Dict

FILE_TO_TABLE: Dict[str, str] = {
    "olist_customers_dataset.csv": "olist_customers",
    "olist_geolocation_dataset.csv": "olist_geolocation",
    "olist_order_items_dataset.csv": "olist_order_items",
    "olist_order_payments_dataset.csv": "olist_order_payments",
    "olist_order_reviews_dataset.csv": "olist_order_reviews",
    "olist_orders_dataset.csv": "olist_orders",
    "olist_products_dataset.csv": "olist_products",
    "olist_sellers_dataset.csv": "olist_sellers",
    "product_category_name_translation.csv": "product_category_name_translation",
    "olist_marketing_qualified_leads_dataset.csv": "olist_marketing_qualified_leads",
    "olist_closed_deals_dataset.csv": "olist_closed_deals",
}

AUDIT_COLUMNS = ("_loaded_at", "_source_file")


def csv_path(raw_dir: Path, filename: str) -> Path:
    if filename not in FILE_TO_TABLE:
        raise KeyError(f"Unknown source file: {filename}")
    return Path(raw_dir) / filename