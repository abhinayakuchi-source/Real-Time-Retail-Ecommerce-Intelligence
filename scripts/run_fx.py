"""Fetch BRL->USD (or other) FX rates from the Frankfurter API into core.fx_rates.

Run from the project root:
  python scripts/run_fx.py                     latest rate only
  python scripts/run_fx.py --cover-olist       history spanning your orders' dates
  python scripts/run_fx.py --history-from 2017-01-01 --history-to 2017-03-31
Exit code 0 = success, 1 = failure. These are EXTERNAL reference rates, not Olist data.
"""
import argparse
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from config.settings import ConfigError, get_settings  # noqa: E402
from src.common.db import DatabaseError, dispose_engines, read_sql  # noqa: E402
from src.common.logger import get_logger  # noqa: E402
from src.live.fx_api import (  # noqa: E402
    FxApiError, fetch_latest, fetch_timeseries, upsert_rates, validate_currency,
)

logger = get_logger("run_fx")


def main() -> int:
    parser = argparse.ArgumentParser(description="Fetch FX rates")
    parser.add_argument("--base", default="BRL")
    parser.add_argument("--quote", default="USD")
    parser.add_argument("--cover-olist", action="store_true",
                        help="fetch history from the first to the last order date in core")
    parser.add_argument("--history-from", type=date.fromisoformat, help="YYYY-MM-DD")
    parser.add_argument("--history-to", type=date.fromisoformat, help="YYYY-MM-DD")
    args = parser.parse_args()

    try:
        settings = get_settings()
        base, quote = validate_currency(args.base), validate_currency(args.quote)
        start, end = args.history_from, args.history_to
        if args.cover_olist:
            span = read_sql("SELECT min(order_purchase_timestamp)::date AS d0, "
                            "max(order_purchase_timestamp)::date AS d1 FROM core.fact_orders"
                            ).iloc[0]
            start, end = span["d0"], span["d1"]
        if bool(start) != bool(end):
            raise ValueError("Give both --history-from and --history-to")

        latest = fetch_latest(settings.fx_api_base_url, base, quote)
        written = upsert_rates([latest])
        print(f"Latest {base}->{quote}: {latest.rate} on {latest.rate_date} (external, ECB reference)")
        if start:
            series = fetch_timeseries(settings.fx_api_base_url, base, quote, start, end)
            written += upsert_rates(series)
            print(f"History requested {start} to {end}: API returned {len(series)} dated rate(s)")

        summary = read_sql(
            "SELECT count(*) AS n, min(rate_date) AS first_date, max(rate_date) AS last_date "
            "FROM core.fx_rates WHERE base_currency = :b AND quote_currency = :q",
            {"b": base, "q": quote}).iloc[0]
        print(f"core.fx_rates now holds {int(summary['n'])} row(s) for {base}->{quote}, "
              f"{summary['first_date']} to {summary['last_date']}")
    except (ConfigError, DatabaseError, FxApiError, ValueError) as exc:
        print(f"[FAIL] {exc}")
        return 1
    finally:
        dispose_engines()
    print(f"[OK] FX load complete ({written} row(s) written or updated)")
    return 0


if __name__ == "__main__":
    sys.exit(main())