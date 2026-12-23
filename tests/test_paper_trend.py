import datetime as dt

import pytest

from scripts.paper_trend import COST, SYMBOLS, run, target_weight

MONDAY = dt.date(2026, 12, 21)


def series(price_of, days_before=200, days_after=15):
    return {
        MONDAY + dt.timedelta(days=n): (price_of(n), price_of(n))
        for n in range(-days_before, days_after)
    }


def both(bars):
    return {symbol: bars for symbol in SYMBOLS}


def test_steady_rise_takes_full_weight_and_falling_market_stays_in_cash():
    assert target_weight(series(lambda n: 100 * 1.001 ** n), MONDAY) == pytest.approx(0.5)
    assert target_weight(series(lambda n: 100 * 0.999 ** n), MONDAY) == 0


def test_high_volatility_shrinks_the_position():
    wild = series(lambda n: 100 * 1.01 ** n * (1.1 if n % 2 else 1.0))
    assert 0 < target_weight(wild, MONDAY) < 0.25


def test_decision_ignores_the_day_being_traded_and_later():
    bars = series(lambda n: 100 * 1.001 ** n)
    changed = {d: (v if d < MONDAY else (1.0, 1.0)) for d, v in bars.items()}
    assert target_weight(changed, MONDAY) == target_weight(bars, MONDAY)


def test_run_buys_once_charges_cost_and_reports_each_monday():
    rows, now = run(both(series(lambda n: 100 * 1.001 ** max(n, -200) if n < 0 else 100.0)), MONDAY)
    assert [r["data"] for r in rows] == ["2026-12-21", "2026-12-28", "2027-01-04"]
    assert rows[0]["saldo_regra"] == pytest.approx(1000 * (1 - COST), abs=0.01)
    assert rows[0]["saldo_regra"] == rows[0]["saldo_segurar"]
    assert now["data"] == "2027-01-04"


def test_run_before_the_first_monday_returns_nothing():
    bars = series(lambda n: 100.0, days_after=0)
    assert run(both(bars), MONDAY) == ([], None)


def test_missing_history_fails_loudly():
    with pytest.raises(KeyError):
        run(both(series(lambda n: 100.0, days_before=50)), MONDAY)
