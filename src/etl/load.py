"""Load validated CSV files into the raw schema and track runs in ops."""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional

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
from src.etl.extract import AUDIT_COLUMNS, FILE_TO_TABLE

logger = get_logger(__name__)


@dataclass
class LoadResult:
    table: str
    csv_rows: int
    loaded_rows: Optional[int]  # None for a dry run


def get_expected_columns(table: str) -> List[str]:
    """Columns of raw.<table> from the database, minus audit columns."""
    if table not in FILE_TO_TABLE.values():
        raise DataValidationError(f"Unknown raw table: {table}")
    with connection_scope() as conn:
        rows = conn.execute(
            text(
                "SELECT column_name FROM information_schema.columns "
                "WHERE table_schema = 'raw' AND table_name = :t ORDER BY ordinal_position"
            ),
            {"t": table},
        ).all()
    cols = [r[0] for r in rows if r[0] not in AUDIT_COLUMNS]
    if not cols:
        raise DataValidationError(f"raw.{table} does not exist. Run scripts/run_ddl.py first.")
    return cols


def start_run(pipeline_name: str) -> int:
    with connection_scope() as conn:
        return conn.execute(
            text("INSERT INTO ops.etl_runs (pipeline_name) VALUES (:p) RETURNING run_id"),
            {"p": pipeline_name},
        ).scalar_one()


def finish_run(run_id: int, status: str, rows_read: int, rows_written: int,
               error: Optional[str] = None) -> None:
    with connection_scope() as conn:
        conn.execute(
            text(
                "UPDATE ops.etl_runs SET finished_at = now(), status = :s, "
                "rows_read = :r, rows_written = :w, error_message = :e WHERE run_id = :id"
            ),
            {"s": status, "r": rows_read, "w": rows_written, "e": error, "id": run_id},
        )


def record_validation(run_id: int, table: str, check: str, passed: bool, details: str) -> None:
    with connection_scope() as conn:
        conn.execute(
            text(
                "INSERT INTO ops.validation_results (run_id, table_name, check_name, passed, details) "
                "VALUES (:id, :t, :c, :p, :d)"
            ),
            {"id": run_id, "t": table, "c": check, "p": passed, "d": details},
        )


def load_csv_to_raw(path: Path, table: str, dry_run: bool = False) -> LoadResult:
    """Validate a CSV, then (unless dry_run) truncate and COPY it into raw.<table>.

    Everything happens in one transaction: on any error the old data stays.
    """
    validate_file_exists(path)
    header = read_header(path)
    validate_header(header, get_expected_columns(table), path.name)
    csv_rows = count_csv_records(path)
    if dry_run:
        return LoadResult(table, csv_rows, None)

    columns = ", ".join(f'"{c}"' for c in header)
    raw_conn = get_engine().raw_connection()
    try:
        cur = raw_conn.cursor()
        cur.execute(f"TRUNCATE TABLE raw.{table}")
        with path.open("r", encoding="utf-8-sig", newline="") as handle:
            cur.copy_expert(
                f"COPY raw.{table} ({columns}) FROM STDIN WITH (FORMAT csv, HEADER true, NULL '')",
                handle,
            )
        cur.execute(f"UPDATE raw.{table} SET _source_file = %s WHERE _source_file IS NULL",
                    (path.name,))
        cur.execute(f"SELECT count(*) FROM raw.{table}")
        loaded = cur.fetchone()[0]
        if loaded != csv_rows:
            raise DataValidationError(
                f"{table}: CSV has {csv_rows} records but table has {loaded} after load"
            )
        raw_conn.commit()
    except Exception:
        raw_conn.rollback()
        raise
    finally:
        raw_conn.close()
    logger.info("Loaded %s rows into raw.%s", loaded, table)
    return LoadResult(table, csv_rows, loaded)