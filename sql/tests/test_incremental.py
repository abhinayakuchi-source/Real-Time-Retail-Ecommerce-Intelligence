from pathlib import Path

import pytest

from src.etl.extract import FILE_TO_TABLE
from src.etl.incremental import FULL_REFRESH_TABLES, NATURAL_KEYS, file_fingerprint

RAW_SQL = (Path(__file__).resolve().parents[1] / "sql" / "ddl" / "002_raw_tables.sql").read_text(
    encoding="utf-8")


def _table_block(table: str) -> str:
    start = RAW_SQL.index(f"CREATE TABLE IF NOT EXISTS raw.{table} (")
    return RAW_SQL[start:RAW_SQL.index(");", start)]


def test_every_table_has_a_key_or_full_refresh_rule():
    for table in FILE_TO_TABLE.values():
        assert (table in NATURAL_KEYS) != (table in FULL_REFRESH_TABLES), table


def test_key_columns_exist_in_raw_ddl():
    for table, keys in NATURAL_KEYS.items():
        block = _table_block(table)
        for key in keys:
            assert key in block, f"{table}.{key}"


def test_fingerprint_is_stable_and_content_sensitive(tmp_path):
    a = tmp_path / "a.csv"
    a.write_text("x,y\n1,2\n")
    first = file_fingerprint(a)
    assert file_fingerprint(a) == first
    a.write_text("x,y\n1,3\n")
    assert file_fingerprint(a) != first


def test_fingerprint_is_sha256_hex(tmp_path):
    a = tmp_path / "a.csv"
    a.write_text("x\n")
    assert len(file_fingerprint(a)) == 64