"""Incrementally load the Olist CSVs into raw (insert-only, fingerprint-driven).

Run from the project root:
  python scripts/run_incremental.py              skip unchanged files
  python scripts/run_incremental.py --force      re-check every file by key
  python scripts/run_incremental.py --only olist_orders_dataset.csv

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
from src.etl.extract import FILE_TO_TABLE, csv_path  # noqa: E402
from src.etl.incremental import incremental_load  # noqa: E402
from src.etl.load import finish_run, record_validation, start_run  # noqa: E402

logger = get_logger("run_incremental")


def main() -> int:
    parser = argparse.ArgumentParser(description="Incremental raw load")
    parser.add_argument("--force", action="store_true", help="ignore fingerprints")
    parser.add_argument("--only", nargs="+", choices=sorted(FILE_TO_TABLE), help="subset of files")
    args = parser.parse_args()

    try:
        settings = get_settings()
    except ConfigError as exc:
        print(f"[FAIL] Configuration: {exc}")
        return 1

    run_id = None
    failures = total_read = total_new = 0
    try:
        run_id = start_run("run_incremental")
        print(f"{'Table':<36}{'CSV rows':>12}{'New rows':>12}  Status")
        for filename in args.only or list(FILE_TO_TABLE):
            table = FILE_TO_TABLE[filename]
            try:
                res = incremental_load(csv_path(settings.data_raw_dir, filename), table, args.force)
            except Exception as exc:  # noqa: BLE001 - report and continue with other files
                failures += 1
                first = str(exc).splitlines()[0] if str(exc) else ""
                message = f"{type(exc).__name__}: {first}"
                logger.error("%s failed: %s", table, message)
                print(f"{table:<36}{'-':>12}{'-':>12}  FAIL  {message}")
                record_validation(run_id, table, "incremental_load", False, message)
                continue
            total_read += res.csv_rows
            total_new += res.new_rows
            shown = "-" if res.status == "unchanged" else f"{res.new_rows:,}"
            print(f"{table:<36}{res.csv_rows:>12,}{shown:>12}  {res.status}")
            record_validation(run_id, table, "incremental_load", True,
                              f"status={res.status} csv={res.csv_rows} new={res.new_rows}")
        finish_run(run_id, "failed" if failures else "success", total_read, total_new,
                   f"{failures} table(s) failed" if failures else None)
    except (DatabaseError, ConfigError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()

    if failures:
        print(f"\n[FAIL] {failures} table(s) failed.")
        return 1
    print("\n[OK] Incremental load complete")
    if total_new:
        print("New rows were added. Run: python scripts/run_transform.py "
              "then python scripts/run_core.py")
    return 0


if __name__ == "__main__":
    sys.exit(main())