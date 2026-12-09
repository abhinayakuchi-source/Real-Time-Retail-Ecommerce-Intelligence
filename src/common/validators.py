"""Reusable data validation helpers for CSV files."""
from __future__ import annotations

import csv
from pathlib import Path
from typing import List, Sequence


class DataValidationError(Exception):
    """Raised when a data file or load fails validation."""


def validate_file_exists(path: Path) -> None:
    if not path.is_file():
        raise DataValidationError(f"File not found: {path}")
    if path.stat().st_size == 0:
        raise DataValidationError(f"File is empty: {path.name}")


def read_header(path: Path) -> List[str]:
    """Return the CSV header. utf-8-sig strips a BOM if the file has one."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        try:
            return [col.strip() for col in next(csv.reader(handle))]
        except StopIteration:
            raise DataValidationError(f"File has no header: {path.name}") from None


def validate_header(actual: Sequence[str], expected: Sequence[str], name: str) -> None:
    """Column order may differ; names must match exactly with no duplicates."""
    if len(set(actual)) != len(actual):
        raise DataValidationError(f"{name}: duplicate column names in header")
    missing = sorted(set(expected) - set(actual))
    extra = sorted(set(actual) - set(expected))
    if missing or extra:
        raise DataValidationError(
            f"{name}: header mismatch. Missing: {missing or 'none'}. Unexpected: {extra or 'none'}"
        )


def count_csv_records(path: Path) -> int:
    """Count data records (header excluded). Handles quoted multi-line fields."""
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        total = sum(1 for _ in csv.reader(handle))
    return max(total - 1, 0)