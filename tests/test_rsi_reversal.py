# -*- coding: utf-8 -*-

"""Estratégia rsi_reversal: compra queda forte, vende na recuperação."""

from unittest.mock import AsyncMock

import pytest

from core.agents.position_manager_agent import PositionManagerAgent
from core.agents.strategy_agent import StrategyAgent
from core.bus.event_bus import EventBus
from core.config.strategy_config import STRATEGY_CONFIG
from core.services.atr_service import atr_service
from core.services.rsi_service import WARMUP_CANDLES, rsi_service
from data.storage.repositories.trades_repository import trades_repository


@pytest.fixture(autouse=True)
def _rsi_mode(monkeypatch):
    monkeypatch.setitem(STRATEGY_CONFIG, "entry_strategy", "rsi_reversal")


def _feed(closes):
    for close in closes:
        rsi_service.update(1, "BTCUSDT", close)
        atr_service.update_candle(1, "BTCUSDT", close + 1, close - 1, close)


def test_rsi_waits_for_warmup_and_follows_direction():
    _feed([100.0] * WARMUP_CANDLES)
    assert rsi_service.value(1, "BTCUSDT") is None

    _feed([100.0 - i for i in range(1, 15)])
    assert rsi_service.value(1, "BTCUSDT") < 1

    _feed([86.0 + 3 * i for i in range(1, 15)])
    assert rsi_service.value(1, "BTCUSDT") > 80


@pytest.mark.asyncio
async def test_buys_only_after_a_sharp_drop():
    agent = StrategyAgent(EventBus())
    agent.bus.publish = AsyncMock()
    agent.signal_quality.validate = lambda payload: (True, "VALID")
    payload = type("P", (), {"user_id": 1, "symbol": "BTCUSDT", "reference_price": 80.0})()

    _feed([100.0 + (i % 2) for i in range(60)])
    await agent._rsi_reversal(payload)
    assert agent.bus.publish.await_count == 0

    _feed([100.0 - 2 * i for i in range(1, 20)])
    await agent._rsi_reversal(payload)
    assert agent.bus.publish.await_count == 1
    del agent.signal_quality.validate


@pytest.mark.asyncio
async def test_sells_when_rsi_recovers_and_ignores_trailing():
    trade = trades_repository.create_trade(
        user_id=1, symbol="BTCUSDT", action="BUY", entry_price=80.0,
        quantity=1.0, stop_loss=60.0, take_profit=200.0, trailing_stop=1.0
    )
    agent = PositionManagerAgent(EventBus())

    _feed([100.0 - i for i in range(60)])
    await agent._process_position(trade, 75.0)
    assert trades_repository.get_trade(trade.id).status == "OPEN"

    _feed([45.0 + 4 * i for i in range(20)])
    await agent._process_position(trade, 90.0)
    closed = trades_repository.get_trade(trade.id)
    assert (closed.status, closed.exit_reason) == ("CLOSED", "RSI_EXIT")


@pytest.mark.asyncio
async def test_failed_rsi_exit_is_retried_after_rsi_falls_back():
    trade = trades_repository.create_trade(
        user_id=1, symbol="BTCUSDT", action="BUY", entry_price=80.0,
        quantity=1.0, stop_loss=60.0, take_profit=200.0, trailing_stop=1.0
    )
    agent = PositionManagerAgent(EventBus())
    agent._close_position = AsyncMock()  # a venda falha: segue aberta

    _feed([45.0 + i for i in range(60)])
    await agent._process_position(trade, 90.0)
    _feed([100.0 - 4 * i for i in range(20)])
    await agent._process_position(trade, 75.0)

    assert agent._close_position.await_count == 2


def test_every_accepted_interval_can_preload_history():
    from data.ingestion.binance_history import INTERVAL_TO_MILLISECONDS

    for interval in ("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h",
                     "6h", "8h", "12h", "1d", "3d", "1w"):
        assert interval in INTERVAL_TO_MILLISECONDS
