"""Verify the local environment for the Retail Intelligence Platform.

Run from the project root:  python scripts/verify_setup.py
Exit code 1 if a required check fails. Data files and the database
are reported as warnings because they may not be ready yet.
"""
import importlib
import os
import sys
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")

PACKAGES = {
    "pandas": "pandas", "numpy": "numpy", "sqlalchemy": "sqlalchemy",
    "psycopg2": "psycopg2-binary", "dotenv": "python-dotenv", "scipy": "scipy",
    "sklearn": "scikit-learn", "statsmodels": "statsmodels",
    "matplotlib": "matplotlib", "seaborn": "seaborn", "plotly": "plotly",
    "streamlit": "streamlit", "requests": "requests", "openpyxl": "openpyxl",
    "pytest": "pytest",
}
ENV_KEYS = ["DB_HOST", "DB_PORT", "DB_NAME", "DB_USER", "DB_PASSWORD"]
OLIST_FILES = [
    "olist_customers_dataset.csv", "olist_geolocation_dataset.csv",
    "olist_order_items_dataset.csv", "olist_order_payments_dataset.csv",
    "olist_order_reviews_dataset.csv", "olist_orders_dataset.csv",
    "olist_products_dataset.csv", "olist_sellers_dataset.csv",
    "product_category_name_translation.csv",
]
FUNNEL_FILES = [
    "olist_marketing_qualified_leads_dataset.csv",
    "olist_closed_deals_dataset.csv",
]


def check_python() -> bool:
    v = sys.version_info
    ok = (3, 10) <= (v.major, v.minor) <= (3, 12)
    print(f"[{'OK' if ok else 'FAIL'}] Python {v.major}.{v.minor}.{v.micro} (need 3.10-3.12)")
    return ok


def check_packages() -> bool:
    ok = True
    for module, pip_name in PACKAGES.items():
        try:
            mod = importlib.import_module(module)
            print(f"[OK] {pip_name} {getattr(mod, '__version__', '')}")
        except ImportError:
            print(f"[FAIL] {pip_name} missing -> pip install -r requirements.txt")
            ok = False
    return ok


def check_env() -> bool:
    ok = True
    if not (ROOT / ".env").exists():
        print("[FAIL] .env not found (copy .env.example to .env)")
        return False
    for key in ENV_KEYS:
        val = os.getenv(key)
        if not val or val == "change_me":
            print(f"[FAIL] {key} is missing or still 'change_me'")
            ok = False
        else:
            print(f"[OK] {key} is set")
    return ok


def check_data() -> None:
    raw = ROOT / os.getenv("DATA_RAW_DIR", "data/raw")
    for group, files in (("Olist core", OLIST_FILES), ("Marketing funnel", FUNNEL_FILES)):
        missing = [f for f in files if not (raw / f).exists()]
        if missing:
            print(f"[WARN] {group}: missing {len(missing)} file(s): {', '.join(missing)}")
        else:
            print(f"[OK] {group}: all {len(files)} files present")


def check_db() -> None:
    try:
        import psycopg2
        conn = psycopg2.connect(
            host=os.getenv("DB_HOST"), port=os.getenv("DB_PORT"),
            dbname=os.getenv("DB_NAME"), user=os.getenv("DB_USER"),
            password=os.getenv("DB_PASSWORD"), connect_timeout=5,
        )
        with conn.cursor() as cur:
            cur.execute("SELECT version();")
            print(f"[OK] PostgreSQL connected: {cur.fetchone()[0]}")
        conn.close()
    except Exception as exc:  # report type only; never print credentials
        print(f"[WARN] PostgreSQL connection failed: {type(exc).__name__}")


def main() -> int:
    print("--- Required checks ---")
    results = [check_python(), check_packages(), check_env()]
    print("--- Readiness checks ---")
    check_data()
    check_db()
    if all(results):
        print("\nRequired checks passed.")
        return 0
    print("\nFix the FAIL items above and rerun.")
    return 1


if __name__ == "__main__":
    sys.exit(main())