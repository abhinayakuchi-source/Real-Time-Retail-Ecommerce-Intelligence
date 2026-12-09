"""Check configuration and database connectivity.

Run from the project root:  python scripts/test_db_connection.py
Exit code 0 = connected, 1 = failure.
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config.settings import ConfigError, get_settings  # noqa: E402
from src.common.db import DatabaseError, check_connection, dispose_engines  # noqa: E402

HINTS = {
    "password authentication failed": "DB_PASSWORD in .env does not match the retail_app user's password.",
    "does not exist": "The database or user is missing. Re-run the CREATE USER / CREATE DATABASE commands from Module 0.",
    "refused": "PostgreSQL is not running or DB_HOST/DB_PORT is wrong. Check the postgresql service in services.msc.",
    "timeout": "The server did not respond. Check DB_HOST/DB_PORT and any firewall.",
}


def main() -> int:
    try:
        s = get_settings()
    except ConfigError as exc:
        print(f"[FAIL] Configuration: {exc}")
        return 1
    print(f"[OK] Settings loaded (host={s.db_host}, port={s.db_port}, "
          f"db={s.db_name}, user={s.db_user})")

    try:
        info = check_connection(s)
    except DatabaseError as exc:
        print(f"[FAIL] Connection: {exc}")
        for key, hint in HINTS.items():
            if key in str(exc).lower():
                print(f"       Hint: {hint}")
        return 1
    finally:
        dispose_engines()

    print("[OK] Connected")
    print(f"     database : {info['database']}")
    print(f"     user     : {info['user']}")
    print(f"     server   : {info['server']}")
    return 0


if __name__ == "__main__":
    sys.exit(main())