"""Apply all SQL files in sql/ddl in filename order. Safe to rerun (IF NOT EXISTS).

Run from the project root:  python scripts/run_ddl.py
Exit code 0 = success, 1 = failure.
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, connection_scope, dispose_engines  # noqa: E402
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("run_ddl")
DDL_DIR = ROOT / "sql" / "ddl"
SCHEMAS = ("raw", "staging", "core", "analytics", "ops", "sim")


def apply_ddl() -> None:
    files = sorted(DDL_DIR.glob("*.sql"))
    if not files:
        raise FileNotFoundError(f"No .sql files found in {DDL_DIR}")
    for path in files:
        sql = path.read_text(encoding="utf-8")
        with connection_scope() as conn:
            conn.exec_driver_sql(sql)
        logger.info("Applied %s", path.name)


def summarize() -> None:
    query = text(
        "SELECT table_schema, count(*) AS n FROM information_schema.tables "
        "WHERE table_schema = ANY(:schemas) AND table_type = 'BASE TABLE' "
        "GROUP BY table_schema"
    )
    with connection_scope() as conn:
        counts = {row[0]: row[1] for row in conn.execute(query, {"schemas": list(SCHEMAS)})}
    print("Tables per schema:")
    for schema in SCHEMAS:
        print(f"  {schema:<10}: {counts.get(schema, 0)}")


def main() -> int:
    try:
        apply_ddl()
        summarize()
    except (ConfigError, DatabaseError, FileNotFoundError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("[OK] DDL applied")
    return 0


if __name__ == "__main__":
    sys.exit(main())