import re
from pathlib import Path

import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.common.db import DatabaseError, connection_scope, dispose_engines

DDL_DIR = Path(__file__).resolve().parents[1] / "sql" / "ddl"
RAW_SQL = (DDL_DIR / "002_raw_tables.sql").read_text(encoding="utf-8")
OPS_SQL = (DDL_DIR / "003_ops_tables.sql").read_text(encoding="utf-8")


def test_all_ddl_files_exist():
    for name in ("001_schemas.sql", "002_raw_tables.sql", "003_ops_tables.sql"):
        assert (DDL_DIR / name).is_file(), name


def test_raw_has_eleven_tables():
    assert len(re.findall(r"CREATE TABLE IF NOT EXISTS raw\.", RAW_SQL)) == 11


def test_raw_keeps_source_column_typos():
    assert "product_name_lenght" in RAW_SQL
    assert "product_description_lenght" in RAW_SQL


def test_every_raw_table_has_audit_columns():
    assert RAW_SQL.count("_loaded_at") == 11
    assert RAW_SQL.count("_source_file") == 11


def test_ops_has_three_tables():
    assert len(re.findall(r"CREATE TABLE IF NOT EXISTS ops\.", OPS_SQL)) == 3


@pytest.mark.integration
def test_schemas_exist_in_database():
    try:
        with connection_scope() as conn:
            rows = conn.execute(text(
                "SELECT schema_name FROM information_schema.schemata"
            )).all()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    names = {r[0] for r in rows}
    if "raw" not in names:
        pytest.skip("DDL not applied yet; run scripts/run_ddl.py")
    assert {"raw", "staging", "core", "analytics", "ops", "sim"} <= names