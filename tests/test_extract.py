from pathlib import Path

import pytest

from src.etl.extract import FILE_TO_TABLE, csv_path

RAW_SQL = (Path(__file__).resolve().parents[1] / "sql" / "ddl" / "002_raw_tables.sql").read_text(
    encoding="utf-8")


def test_eleven_sources_mapped():
    assert len(FILE_TO_TABLE) == 11
    assert len(set(FILE_TO_TABLE.values())) == 11


def test_every_mapped_table_is_defined_in_ddl():
    for table in FILE_TO_TABLE.values():
        assert f"CREATE TABLE IF NOT EXISTS raw.{table} " in RAW_SQL, table


def test_unknown_file_rejected():
    with pytest.raises(KeyError):
        csv_path(Path("."), "not_a_source.csv")