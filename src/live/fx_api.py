"""Client for the Frankfurter FX API (ECB reference rates). External data, no API key."""
from __future__ import annotations

import math
import re
import time
from dataclasses import dataclass
from datetime import date, timedelta
from typing import Any, Dict, Iterator, List, Mapping, Tuple

import requests
from sqlalchemy import text

from src.common.db import connection_scope
from src.common.logger import get_logger

logger = get_logger(__name__)
_CODE = re.compile(r"^[A-Z]{3}$")


class FxApiError(Exception):
    """FX API failure or unexpected response."""


@dataclass(frozen=True)
class FxRate:
    rate_date: date
    base_currency: str
    quote_currency: str
    rate: float


def validate_currency(code: str) -> str:
    cleaned = str(code).strip().upper()
    if not _CODE.match(cleaned):
        raise FxApiError(f"Invalid currency code: {code!r}")
    return cleaned


def date_chunks(start: date, end: date, days: int = 90) -> Iterator[Tuple[date, date]]:
    """Inclusive, non-overlapping windows covering start..end."""
    if end < start:
        raise ValueError("end must not be before start")
    current = start
    while current <= end:
        stop = min(current + timedelta(days=days - 1), end)
        yield current, stop
        current = stop + timedelta(days=1)


def _valid_rate(value: Any) -> float:
    rate = float(value)
    if not math.isfinite(rate) or rate <= 0:
        raise ValueError("rate must be a positive number")
    return rate


def parse_latest(payload: Mapping[str, Any], base: str, quote: str) -> FxRate:
    try:
        if payload.get("base", base) != base:
            raise FxApiError("Response base currency does not match the request")
        return FxRate(date.fromisoformat(payload["date"]), base, quote,
                      _valid_rate(payload["rates"][quote]))
    except FxApiError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise FxApiError("Unexpected response shape from FX API") from None


def parse_timeseries(payload: Mapping[str, Any], base: str, quote: str) -> List[FxRate]:
    try:
        if payload.get("base", base) != base:
            raise FxApiError("Response base currency does not match the request")
        rates = [FxRate(date.fromisoformat(day), base, quote, _valid_rate(values[quote]))
                 for day, values in payload["rates"].items()]
    except FxApiError:
        raise
    except (KeyError, TypeError, ValueError, AttributeError):
        raise FxApiError("Unexpected response shape from FX API") from None
    if not rates:
        raise FxApiError("FX API returned no rates for this range")
    return sorted(rates, key=lambda r: r.rate_date)


def _get_json(url: str, params: Mapping[str, str], timeout: int = 15, retries: int = 3) -> Dict:
    last = "unknown"
    for attempt in range(1, retries + 1):
        try:
            resp = requests.get(url, params=params, timeout=timeout)
            if resp.status_code == 200:
                return resp.json()
            if 400 <= resp.status_code < 500:
                raise FxApiError(f"FX API rejected the request (HTTP {resp.status_code})")
            last = f"HTTP {resp.status_code}"
        except (requests.RequestException, ValueError) as exc:
            last = type(exc).__name__
        if attempt < retries:
            time.sleep(2 ** attempt)
    raise FxApiError(f"FX API unavailable after {retries} attempts ({last})")


def _require_url(base_url: str) -> str:
    if not base_url:
        raise FxApiError("FX_API_BASE_URL is empty. Set it in .env (see Module 10).")
    return base_url.rstrip("/")


def fetch_latest(base_url: str, base: str, quote: str) -> FxRate:
    base, quote = validate_currency(base), validate_currency(quote)
    payload = _get_json(f"{_require_url(base_url)}/latest", {"base": base, "symbols": quote})
    return parse_latest(payload, base, quote)


def fetch_timeseries(base_url: str, base: str, quote: str, start: date, end: date) -> List[FxRate]:
    base, quote = validate_currency(base), validate_currency(quote)
    root = _require_url(base_url)
    found: Dict[date, FxRate] = {}
    for s, e in date_chunks(start, end):
        payload = _get_json(f"{root}/{s.isoformat()}..{e.isoformat()}",
                            {"base": base, "symbols": quote})
        for rate in parse_timeseries(payload, base, quote):
            found[rate.rate_date] = rate
    return [found[d] for d in sorted(found)]


def upsert_rates(rates: List[FxRate]) -> int:
    """Insert or update by (rate_date, base, quote). Rerunning never duplicates rows."""
    if not rates:
        return 0
    rows = [{"d": r.rate_date, "b": r.base_currency, "q": r.quote_currency, "r": r.rate}
            for r in rates]
    with connection_scope() as conn:
        conn.execute(text(
            "INSERT INTO core.fx_rates (rate_date, base_currency, quote_currency, rate) "
            "VALUES (:d, :b, :q, :r) ON CONFLICT (rate_date, base_currency, quote_currency) "
            "DO UPDATE SET rate = EXCLUDED.rate, fetched_at = now()"), rows)
    logger.info("Upserted %s FX rate row(s)", len(rows))
    return len(rows)