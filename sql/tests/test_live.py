from datetime import date, datetime, timezone

import numpy as np
import pandas as pd
import pytest
from sqlalchemy import text

from config.settings import ConfigError
from src.common.db import DatabaseError, connection_scope, dispose_engines
from src.live.fx_api import (
    FxApiError, date_chunks, parse_latest, parse_timeseries, validate_currency,
)
from src.live.order_simulator import generate_orders

NOW = datetime(2030, 1, 1, 12, 0, tzinfo=timezone.utc)
TEMPLATES = pd.DataFrame({
    "product_id": ["p1", "p2", "p3"], "seller_id": ["s1", "s2", "s3"],
    "price": [10.0, 20.5, 99.99], "freight_value": [5.0, 7.25, 12.5],
})


def _gen(seed=1, n=50):
    return generate_orders(TEMPLATES, ["c1", "c2", "c3"], ["credit_card", "boleto"], [7, 3],
                           [1, 2, 3], [80, 15, 5], n, "b1", NOW, np.random.default_rng(seed))


def test_parse_latest_ok():
    payload = {"base": "BRL", "date": "2030-01-02", "rates": {"USD": 0.2}}
    r = parse_latest(payload, "BRL", "USD")
    assert r.rate_date == date(2030, 1, 2) and r.rate == 0.2


def test_parse_latest_rejects_bad_payloads():
    bad = [{}, {"date": "2030-01-02", "rates": {}}, {"date": "x", "rates": {"USD": 1}},
           {"date": "2030-01-02", "rates": {"USD": -1}},
           {"base": "EUR", "date": "2030-01-02", "rates": {"USD": 1}}]
    for payload in bad:
        with pytest.raises(FxApiError):
            parse_latest(payload, "BRL", "USD")


def test_parse_timeseries_sorted_and_nonempty():
    payload = {"base": "BRL", "rates": {"2030-01-03": {"USD": 0.3}, "2030-01-02": {"USD": 0.2}}}
    out = parse_timeseries(payload, "BRL", "USD")
    assert [r.rate_date.day for r in out] == [2, 3]
    with pytest.raises(FxApiError):
        parse_timeseries({"base": "BRL", "rates": {}}, "BRL", "USD")


def test_date_chunks_cover_range_without_overlap():
    chunks = list(date_chunks(date(2030, 1, 1), date(2030, 12, 31), days=90))
    assert chunks[0][0] == date(2030, 1, 1) and chunks[-1][1] == date(2030, 12, 31)
    for (_, prev_end), (nxt_start, _) in zip(chunks, chunks[1:]):
        assert (nxt_start - prev_end).days == 1
    with pytest.raises(ValueError):
        list(date_chunks(date(2030, 2, 1), date(2030, 1, 1)))


def test_currency_code_validation():
    assert validate_currency(" usd ") == "USD"
    for bad in ("US", "USDX", "U5D", ""):
        with pytest.raises(FxApiError):
            validate_currency(bad)


def test_simulated_orders_are_labeled_and_unique():
    orders, items = _gen()
    assert orders["is_simulated"].all() and items["is_simulated"].all()
    assert orders["order_id"].is_unique and orders["order_id"].str.startswith("SIM-").all()
    assert set(items["order_id"]) == set(orders["order_id"])
    assert not items.duplicated(["order_id", "order_item_id"]).any()


def test_order_totals_match_items():
    orders, items = _gen()
    sums = items.groupby("order_id")[["price", "freight_value"]].sum()
    merged = orders.set_index("order_id").join(sums)
    assert np.allclose(merged["items_revenue"], merged["price"])
    assert np.allclose(merged["freight_total"], merged["freight_value"])
    assert np.allclose(merged["payment_value"], merged["price"] + merged["freight_value"])
    assert (merged["items_count"] == items.groupby("order_id").size()).all()


def test_same_seed_same_values():
    a, _ = _gen(seed=7)
    b, _ = _gen(seed=7)
    pd.testing.assert_frame_equal(a, b)


def test_generate_rejects_bad_input():
    rng = np.random.default_rng(1)
    with pytest.raises(ValueError):
        generate_orders(TEMPLATES, ["c1"], ["x"], [1], [1], [1], 0, "b", NOW, rng)
    with pytest.raises(ValueError):
        generate_orders(TEMPLATES.iloc[0:0], ["c1"], ["x"], [1], [1], [1], 5, "b", NOW, rng)
    with pytest.raises(ValueError):
        generate_orders(TEMPLATES, ["c1"], ["x", "y"], [1], [1], [1], 5, "b", NOW, rng)


@pytest.mark.integration
def test_simulated_ids_never_overlap_real_orders():
    try:
        with connection_scope() as conn:
            exists = conn.execute(text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'sim' AND table_name = 'orders_simulated'")).scalar_one()
            core = conn.execute(text(
                "SELECT count(*) FROM information_schema.tables "
                "WHERE table_schema = 'core' AND table_name = 'fact_orders'")).scalar_one()
            if not exists or not core:
                pytest.skip("Run scripts/run_ddl.py and run_core.py first")
            overlap = conn.execute(text(
                "SELECT count(*) FROM sim.orders_simulated s "
                "JOIN core.fact_orders o ON o.order_id = s.order_id")).scalar_one()
            unflagged = conn.execute(text(
                "SELECT count(*) FROM sim.orders_simulated WHERE NOT is_simulated")).scalar_one()
    except (ConfigError, DatabaseError) as exc:
        pytest.skip(f"Database not reachable: {exc}")
    finally:
        dispose_engines()
    assert overlap == 0 and unflagged == 0