"""Validate and load the Olist CSVs into the raw schema.

Run from the project root:
  python scripts/load_raw.py --dry-run     validate only, load nothing
  python scripts/load_raw.py               full refresh of all raw tables
  python scripts/load_raw.py --only olist_orders_dataset.csv

Exit code 0 = success, 1 = any failure.
"""
import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import ConfigError, get_settings  # noqa: E402
from src.common.db import DatabaseError, dispose_engines  # noqa: E402
from src.common.logger import get_logger  # noqa: E402
from src.common.validators import DataValidationError  # noqa: E402
from src.etl.extract import FILE_TO_TABLE, csv_path  # noqa: E402
from src.etl.load import (  # noqa: E402
    finish_run, load_csv_to_raw, record_validation, start_run,
)

logger = get_logger("load_raw")


def main() -> int:
    parser = argparse.ArgumentParser(description="Load Olist CSVs into raw schema")
    parser.add_argument("--dry-run", action="store_true", help="validate only")
    parser.add_argument("--only", nargs="+", choices=sorted(FILE_TO_TABLE), help="subset of files")
    args = parser.parse_args()

    try:
        settings = get_settings()
    except ConfigError as exc:
        print(f"[FAIL] Configuration: {exc}")
        return 1

    files = args.only or list(FILE_TO_TABLE)
    run_id = None
    failures = 0
    total_read = total_written = 0
    try:
        if not args.dry_run:
            run_id = start_run("load_raw")
        print(f"{'Table':<36}{'CSV rows':>12}{'Loaded':>12}  Status")
        for filename in files:
            table = FILE_TO_TABLE[filename]
            try:
                result = load_csv_to_raw(csv_path(settings.data_raw_dir, filename),
                                         table, dry_run=args.dry_run)
            except (DataValidationError, DatabaseError, Exception) as exc:
                failures += 1
                message = f"{type(exc).__name__}: {str(exc).splitlines()[0] if str(exc) else ''}"
                logger.error("%s failed: %s", table, message)
                print(f"{table:<36}{'-':>12}{'-':>12}  FAIL  {message}")
                if run_id:
                    record_validation(run_id, table, "load", False, message)
                continue
            total_read += result.csv_rows
            total_written += result.loaded_rows or 0
            loaded = "-" if result.loaded_rows is None else f"{result.loaded_rows:,}"
            print(f"{table:<36}{result.csv_rows:>12,}{loaded:>12}  OK")
            if run_id:
                record_validation(run_id, table, "header_and_row_count", True,
                                  f"csv={result.csv_rows} loaded={result.loaded_rows}")
        if run_id:
            finish_run(run_id, "failed" if failures else "success", total_read, total_written,
                       f"{failures} table(s) failed" if failures else None)
    except (DatabaseError, ConfigError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()

    if failures:
        print(f"\n[FAIL] {failures} table(s) failed. See messages above.")
        return 1
    print("\n[OK] Dry run passed" if args.dry_run else "\n[OK] Raw load complete")
    return 0


if __name__ == "__main__":
    sys.exit(main())