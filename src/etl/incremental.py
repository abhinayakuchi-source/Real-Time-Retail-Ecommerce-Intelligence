"""Incremental (insert-only) loading into raw, driven by file fingerprints."""
from __future__ import annotations

import hashlib
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional, Tuple

from sqlalchemy import text

from src.common.db import connection_scope, get_engine
from src.common.logger import get_logger
from src.common.validators import (
    DataValidationError,
    count_csv_records,
    read_header,
    validate_file_exists,
    validate_header,
)
from src.etl.extract import FILE_TO_TABLE
from src.etl.load import get_expected_columns, load_csv_to_raw

logger = get_logger(__name__)

# Natural key per raw table. Geolocation has none, so it is fully refreshed.
NATURAL_KEYS: Dict[str, Tuple[str, ...]] = {
    "olist_customers": ("customer_id",),
    "olist_orders": ("order_id",),
    "olist_order_items": ("order_id", "order_item_id"),
    "olist_order_payments": ("order_id", "payment_sequential"),
    "olist_order_reviews": ("review_id", "order_id"),
    "olist_products": ("product_id",),
    "olist_sellers": ("seller_id",),
    "product_category_name_translation": ("product_category_name",),
    "olist_marketing_qualified_leads": ("mql_id",),
    "olist_closed_deals": ("mql_id",),
}
FULL_REFRESH_TABLES = frozenset({"olist_geolocation"})


@dataclass
class IncrementalResult:
    table: str
    status: str            # unchanged | incremental | refreshed
    csv_rows: int
    new_rows: int


def file_fingerprint(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def get_watermark(source_name: str) -> Optional[str]:
    with connection_scope() as conn:
        return conn.execute(
            text("SELECT watermark_value FROM ops.etl_watermark WHERE source_name = :s"),
            {"s": source_name},
        ).scalar_one_or_none()


def set_watermark(source_name: str, value: str) -> None:
    with connection_scope() as conn:
        conn.execute(
            text(
                "INSERT INTO ops.etl_watermark (source_name, watermark_value, updated_at) "
                "VALUES (:s, :v, now()) ON CONFLICT (source_name) "
                "DO UPDATE SET watermark_value = EXCLUDED.watermark_value, updated_at = now()"
            ),
            {"s": source_name, "v": value},
        )


def incremental_load(path: Path, table: str, force: bool = False) -> IncrementalResult:
    """Load only new keys from path into raw.<table>. One transaction per table."""
    if table not in FILE_TO_TABLE.values():
        raise DataValidationError(f"Unknown raw table: {table}")
    validate_file_exists(path)
    header = read_header(path)
    validate_header(header, get_expected_columns(table), path.name)
    csv_rows = count_csv_records(path)
    fingerprint = file_fingerprint(path)

    if not force and get_watermark(path.name) == fingerprint:
        return IncrementalResult(table, "unchanged", csv_rows, 0)

    if table in FULL_REFRESH_TABLES:
        result = load_csv_to_raw(path, table)
        set_watermark(path.name, fingerprint)
        return IncrementalResult(table, "refreshed", csv_rows, result.loaded_rows or 0)

    keys = NATURAL_KEYS[table]
    cols = ", ".join(f'"{c}"' for c in header)
    t_cols = ", ".join(f't."{c}"' for c in header)
    on_clause = " AND ".join(f'r."{k}" = t."{k}"' for k in keys)
    tmp = f"tmp_{table}"

    raw_conn = get_engine().raw_connection()
    try:
        cur = raw_conn.cursor()
        cur.execute(f"CREATE TEMP TABLE {tmp} (LIKE raw.{table} INCLUDING DEFAULTS) ON COMMIT DROP")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            cur.copy_expert(
                f"COPY {tmp} ({cols}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')", handle)
        cur.execute(f"SELECT count(*) FROM {tmp}")
        staged = cur.fetchone()[0]
        if staged != csv_rows:
            raise DataValidationError(
                f"{table}: CSV has {csv_rows} records but {staged} reached the temp table")
        cur.execute(
            f'INSERT INTO raw.{table} ({cols}, "_source_file") '
            f"SELECT {t_cols}, %s FROM {tmp} t "
            f"WHERE NOT EXISTS (SELECT 1 FROM raw.{table} r WHERE {on_clause})",
            (path.name,),
        )
        new_rows = cur.rowcount
        cur.execute(
            "INSERT INTO ops.etl_watermark (source_name, watermark_value, updated_at) "
            "VALUES (%s, %s, now()) ON CONFLICT (source_name) "
            "DO UPDATE SET watermark_value = EXCLUDED.watermark_value, updated_at = now()",
            (path.name, fingerprint),
        )
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()
    logger.info("Incremental load raw.%s: %s new row(s)", table, new_rows)
    return IncrementalResult(table, "incremental", csv_rows, new_rows)