"""Check that every project file exists, is not empty, and (for .py) parses.

Run from the project root:  python scripts/check_project_files.py
Exit code 0 = complete, 1 = something missing, empty or broken.
"""
import ast
import sys
from pathlib import Path
from typing import List, Tuple

ROOT = Path(__file__).resolve().parents[1]

MANIFEST = [
    ".gitignore", ".env.example", "requirements.txt", "pytest.ini", "README.md",
    "config/__init__.py", "config/settings.py",
    "src/__init__.py", "src/common/__init__.py", "src/etl/__init__.py",
    "src/analytics/__init__.py", "src/live/__init__.py", "tests/__init__.py",
    "src/common/db.py", "src/common/logger.py", "src/common/validators.py",
    "src/common/reporting.py",
    "src/etl/extract.py", "src/etl/load.py", "src/etl/incremental.py",
    "src/analytics/anomaly.py", "src/analytics/clv.py", "src/analytics/delivery.py",
    "src/analytics/excel_report.py", "src/analytics/forecasting.py", "src/analytics/rfm.py",
    "src/analytics/stats_tests.py",
    "src/live/fx_api.py", "src/live/order_simulator.py",
    "sql/ddl/001_schemas.sql", "sql/ddl/002_raw_tables.sql", "sql/ddl/003_ops_tables.sql",
    "sql/ddl/004_fx_sim_tables.sql",
    "sql/transforms/010_staging.sql", "sql/transforms/020_core.sql",
    "sql/analytics/030_views.sql", "sql/analytics/040_cohorts.sql",
    "scripts/verify_setup.py", "scripts/test_db_connection.py", "scripts/run_ddl.py",
    "scripts/load_raw.py", "scripts/run_incremental.py", "scripts/run_transform.py",
    "scripts/run_core.py", "scripts/run_analytics.py", "scripts/run_eda.py",
    "scripts/run_hypothesis_tests.py", "scripts/run_customer_analytics.py",
    "scripts/run_forecast_anomaly.py", "scripts/run_fx.py", "scripts/run_simulator.py",
    "scripts/export_excel.py", "scripts/powerbi_reference_values.py",
    "scripts/check_project_files.py", "scripts/run_pipeline.py",
    "scripts/generate_data_dictionary.py", "scripts/generate_results_summary.py",
    "streamlit_app/app_common.py", "streamlit_app/Executive_Summary.py",
    "streamlit_app/pages/2_Sales_Analytics.py", "streamlit_app/pages/3_Customer_Segmentation.py",
    "streamlit_app/pages/4_Cohort_and_CLV.py", "streamlit_app/pages/5_Delivery_Performance.py",
    "streamlit_app/pages/6_Forecast_and_Anomalies.py",
    "streamlit_app/pages/7_Live_Transaction_Monitor.py",
    "docs/powerbi/dax_measures.md", "docs/powerbi/model_and_pages.md",
    "docs/excel_power_query.md", "docs/architecture.md", "docs/runbook.md",
    "tests/test_setup.py", "tests/test_config.py", "tests/test_logger.py", "tests/test_db.py",
    "tests/test_ddl.py", "tests/test_validators.py", "tests/test_extract.py",
    "tests/test_staging.py", "tests/test_core.py", "tests/test_incremental.py",
    "tests/test_analytics.py", "tests/test_stats_tests.py", "tests/test_customer_analytics.py",
    "tests/test_forecast_anomaly.py", "tests/test_live.py", "tests/test_excel_report.py",
    "tests/test_powerbi_docs.py", "tests/test_streamlit_app.py", "tests/test_reporting.py",
    "tests/test_project_files.py", "tests/test_pipeline_plan.py",
]
# Package markers may legitimately be empty.
MAY_BE_EMPTY = {p for p in MANIFEST if p.endswith("__init__.py")}


def find_missing(root: Path) -> List[str]:
    return [p for p in MANIFEST if not (root / p).is_file()]


def find_empty(root: Path) -> List[str]:
    return [p for p in MANIFEST if (root / p).is_file() and p not in MAY_BE_EMPTY
            and (root / p).stat().st_size == 0]


def find_syntax_errors(root: Path) -> List[Tuple[str, str]]:
    """Python files that do not parse: usually a truncated paste."""
    bad = []
    for rel in MANIFEST:
        path = root / rel
        if rel.endswith(".py") and path.is_file():
            try:
                ast.parse(path.read_text(encoding="utf-8-sig"), filename=rel)
            except SyntaxError as exc:
                bad.append((rel, f"line {exc.lineno}: {exc.msg}"))
            except UnicodeDecodeError:
                bad.append((rel, "not valid UTF-8"))
    return bad


def main() -> int:
    missing, empty, broken = find_missing(ROOT), find_empty(ROOT), find_syntax_errors(ROOT)
    print(f"Checked {len(MANIFEST)} expected files in {ROOT}")
    for title, items in (("MISSING", missing), ("EMPTY", empty)):
        if items:
            print(f"\n[{title}] {len(items)} file(s):")
            for item in items:
                print(f"  {item}")
    if broken:
        print(f"\n[SYNTAX ERROR] {len(broken)} file(s) (often a truncated paste):")
        for rel, msg in broken:
            print(f"  {rel}: {msg}")
    if missing or empty or broken:
        print("\n[FAIL] Fix the files above, then rerun.")
        return 1
    print("[OK] All expected files are present, non-empty and parse.")
    return 0


if __name__ == "__main__":
    sys.exit(main())