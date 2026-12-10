"""Create the analytics views and print each view's row count plus the KPI row.

Run from the project root:  python scripts/run_analytics.py
Exit code 0 = success, 1 = failure.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from sqlalchemy import text  # noqa: E402

from config.settings import ConfigError  # noqa: E402
from src.common.db import DatabaseError, connection_scope, dispose_engines  # noqa: E402
from src.common.logger import get_logger  # noqa: E402

logger = get_logger("run_analytics")
SQL_FILE = ROOT / "sql" / "analytics" / "030_views.sql"


def main() -> int:
    try:
        if not SQL_FILE.is_file():
            raise FileNotFoundError(f"Missing {SQL_FILE}")
        sql = SQL_FILE.read_text(encoding="utf-8")
        views = re.findall(r"CREATE VIEW analytics\.(\w+) AS", sql)
        with connection_scope() as conn:  # one transaction: all views or none
            conn.exec_driver_sql(sql)

        print(f"{'View':<34}{'Rows':>10}")
        with connection_scope() as conn:
            for view in views:  # names come from our own SQL file
                n = conn.execute(text(f"SELECT count(*) FROM analytics.{view}")).scalar_one()
                print(f"{view:<34}{n:>10,}")
            kpi = conn.execute(text("SELECT * FROM analytics.v_executive_kpis")).mappings().one()
        print("\nv_executive_kpis (computed from your data):")
        for key, value in kpi.items():
            print(f"  {key:<22}: {value}")
    except (ConfigError, DatabaseError, FileNotFoundError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print("\n[OK] Analytics views created")
    return 0


if __name__ == "__main__":
    sys.exit(main())