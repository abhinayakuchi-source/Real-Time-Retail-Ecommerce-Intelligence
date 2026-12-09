import pytest

from src.common.validators import (
    DataValidationError, count_csv_records, read_header,
    validate_file_exists, validate_header,
)


def test_missing_file_rejected(tmp_path):
    with pytest.raises(DataValidationError):
        validate_file_exists(tmp_path / "nope.csv")


def test_empty_file_rejected(tmp_path):
    f = tmp_path / "empty.csv"
    f.write_text("")
    with pytest.raises(DataValidationError):
        validate_file_exists(f)


def test_header_strips_bom(tmp_path):
    f = tmp_path / "bom.csv"
    f.write_bytes("\ufeffa,b\n1,2\n".encode("utf-8"))
    assert read_header(f) == ["a", "b"]


def test_header_order_can_differ():
    validate_header(["b", "a"], ["a", "b"], "t")


def test_header_missing_and_extra_reported():
    with pytest.raises(DataValidationError) as exc:
        validate_header(["a", "z"], ["a", "b"], "t")
    assert "b" in str(exc.value) and "z" in str(exc.value)


def test_duplicate_header_rejected():
    with pytest.raises(DataValidationError):
        validate_header(["a", "a"], ["a"], "t")


def test_count_records_handles_multiline_quoted_field(tmp_path):
    f = tmp_path / "multi.csv"
    f.write_text('id,msg\n1,"line one\nline two"\n2,plain\n', encoding="utf-8")
    assert count_csv_records(f) == 2