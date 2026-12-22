# -*- coding: utf-8 -*-

"""Um teste por correção de segurança do fluxo LIVE. Sem rede."""

from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

import pytest

from core.agents.position_manager_agent import PositionManagerAgent
from core.agents.risk_agent import RiskAgent
from core.bus.event_bus import EventBus
from core.contracts.messages import StrategySignalMessage, StrategySignalPayload
from core.services import binance_trading_client as btc
from core.services import exchange_filters
from core.services.execution_router import ExecutionRouter
from data.storage.repositories.trades_repository import trades_repository

LIVE = "core.services.execution_router.settings.MODE"
PM_LIVE = "core.agents.position_manager_agent.settings.MODE"


def _client():
    return btc.BinanceTradingClient(api_key="k", api_secret="s", testnet=True)


def _payload():
    return SimpleNamespace(
        user_id=1, symbol="BTCUSDT", signal="BUY", entry_price=100.0,
        quantity=1.0, stop_loss=95.0, take_profit=110.0, trailing_stop=2.0
    )


def _trade():
    return trades_repository.create_trade(
        user_id=1, symbol="BTCUSDT", action="BUY", entry_price=100.0,
        quantity=1.0, stop_loss=95.0, take_profit=110.0, trailing_stop=2.0,
        order_list_id="5"
    )


@pytest.mark.asyncio
async def test_ambiguous_market_order_is_recovered_with_fills(monkeypatch):
    monkeypatch.setattr(btc, "ORDER_LOOKUP_DELAYS_SECONDS", (0,))
    client = _client()
    client._request = AsyncMock(side_effect=[
        btc.BinanceTradingError("timeout"),
        {"status": "FILLED", "orderId": 9, "executedQty": "1.0"},
        [{"commission": "0.001", "commissionAsset": "BTC"}],
    ])

    order = await client.place_market_order("BTCUSDT", "BUY", 1.0)

    assert order["fills"][0]["commissionAsset"] == "BTC"
    assert client._request.await_args_list[2].args[1] == "/api/v3/myTrades"


@pytest.mark.asyncio
async def test_partial_sell_is_not_success():
    client = _client()
    client._request = AsyncMock(return_value={"executedQty": "0.4"})

    with pytest.raises(btc.BinanceTradingError) as error:
        await client.place_market_order("BTCUSDT", "SELL", 1.0)

    assert error.value.executed_qty == 0.4


@pytest.mark.asyncio
async def test_rate_limit_retry_is_signed_again():
    signed = []

    class _Response:
        headers = {"Retry-After": "0"}
        status = 429

        async def text(self):
            return ""

        async def __aenter__(self):
            return self

        async def __aexit__(self, *args):
            return False

    class _Session(_Response):
        def request(self, method, url, **kwargs):
            signed.append(url)
            return _Response()

    clock = iter(range(1, 100))

    with patch.object(btc.aiohttp, "ClientSession", _Session), \
            patch.object(btc.time, "time", lambda: next(clock)):
        with pytest.raises(btc.BinanceTradingError) as error:
            await _client().get_account_info()

    assert len(set(signed)) == btc.MAX_RATE_LIMIT_RETRIES
    assert error.value.binance_code == -1003


@pytest.mark.asyncio
async def test_unresolved_entry_blocks_symbol():
    router = ExecutionRouter()

    with patch(LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "place_market_order",
        new=AsyncMock(side_effect=btc.BinanceTradingError("timeout"))
    ), patch(
        "core.services.execution_router.send_alert", new=AsyncMock()
    ) as alert:
        await router.execute(_payload())
        second = await router.execute(_payload())

    assert second.reason == "SYMBOL_BLOCKED"
    assert alert.await_args.args[0] == "CRITICAL"


@pytest.mark.asyncio
async def test_create_trade_failure_blocks_symbol():
    router = ExecutionRouter()
    router.positions = SimpleNamespace(
        create_trade=lambda **kwargs: (_ for _ in ()).throw(OSError("db")),
        get_pending=lambda symbol=None: [],
        add_pending=lambda **kwargs: 1,
        delete_pending=lambda trade_id: None
    )

    with patch(LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "place_market_order",
        new=AsyncMock(return_value={
            "executedQty": "1", "cummulativeQuoteQty": "100"
        })
    ), patch.object(
        btc.BinanceTradingClient, "place_oco_sell_order",
        new=AsyncMock(return_value={"orderListId": 1})
    ):
        result = await router.execute(_payload())

    assert result.reason == "LIVE_POSITION_OPENED_RECORD_FAILED"
    assert router.blocked_symbols == {"BTCUSDT"}


async def _run_exit(price, status, sold=0.0):
    trade = _trade()
    agent = PositionManagerAgent(EventBus())
    sell = AsyncMock(return_value={})

    with patch(PM_LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "get_order_list_status",
        new=AsyncMock(return_value={"listOrderStatus": status})
    ), patch.object(
        btc.BinanceTradingClient, "cancel_order_list",
        new=AsyncMock(return_value={
            "orderReports": [{"executedQty": str(sold)}]
        })
    ), patch.object(
        btc.BinanceTradingClient, "get_open_orders",
        new=AsyncMock(return_value=[])
    ), patch.object(
        btc.BinanceTradingClient, "place_market_order", new=sell
    ), patch(
        "core.agents.position_manager_agent.oco_sold_quantity",
        new=AsyncMock(return_value=sold)
    ):
        await agent._close_position(trade, price, "STOP_LOSS", 0.0, "ERROR")

    return trades_repository.get_trade(trade.id), sell


@pytest.mark.asyncio
async def test_all_done_partial_oco_sells_only_the_remainder():
    trade, sell = await _run_exit(94.95, "ALL_DONE", sold=0.4)

    assert sell.await_args.kwargs["quantity"] == pytest.approx(0.6)
    assert trade.status == "CLOSED"


@pytest.mark.asyncio
async def test_stop_gap_without_fill_escalates_to_market():
    trade, sell = await _run_exit(90.0, "EXECUTING")

    assert sell.await_args.kwargs["quantity"] == 1.0
    assert trade.status == "CLOSED"


@pytest.mark.asyncio
async def test_no_live_client_keeps_trade_open():
    trade = _trade()
    agent = PositionManagerAgent(EventBus())
    agent._get_live_client = lambda: None

    with patch(PM_LIVE, "live"), patch(
        "core.agents.position_manager_agent.send_alert", new=AsyncMock()
    ) as alert:
        await agent._close_position(trade, 90.0, "STOP_LOSS", 0.0, "ERROR")

    assert trades_repository.get_trade(trade.id).status == "OPEN"
    alert.assert_awaited_once()


@pytest.mark.asyncio
async def test_paper_exit_applies_slippage():
    trade = _trade()
    agent = PositionManagerAgent(EventBus())

    await agent._close_position(trade, 110.0, "TAKE_PROFIT", 0.0, "SUCCESS")

    assert trades_repository.get_trade(trade.id).current_price < 110.0


@pytest.mark.asyncio
async def test_live_startup_without_usdt_balance_aborts():
    from apps.trader.runner import _sync_live_account

    with patch.object(
        btc.BinanceTradingClient, "get_account_info",
        new=AsyncMock(return_value={"balances": []})
    ), patch(
        "apps.trader.runner.send_alert", new=AsyncMock()
    ) as alert, patch("apps.trader.runner.settings.BINANCE_TESTNET", True):
        with pytest.raises(RuntimeError):
            await _sync_live_account()

    alert.assert_awaited_once()


@pytest.mark.asyncio
async def test_load_filters_raises_on_incomplete_filters():
    client = SimpleNamespace(
        get_symbol_filters=AsyncMock(return_value={"min_qty": 0.1})
    )

    with pytest.raises(RuntimeError):
        await exchange_filters.load_filters(client, ["BTCUSDT"])


@pytest.mark.asyncio
async def test_stop_leg_below_min_notional_is_blocked(monkeypatch):
    bus = EventBus()
    agent = RiskAgent(bus)
    agent._calculate_position_size = lambda *a, **k: 0.101
    agent._apply_exposure_limit = lambda price, quantity: quantity
    # entrada 10.10 >= 10, stop (0.1008 * ~95) < 10
    monkeypatch.setitem(
        exchange_filters._cache, "BTCUSDT",
        {**exchange_filters._DEFAULTS, "min_notional": 10.0}
    )
    bus.publish = AsyncMock()

    await agent.on_message(StrategySignalMessage(
        sender="test",
        payload=StrategySignalPayload(
            user_id=1, symbol="BTCUSDT", signal="BUY",
            entry_price=100.0, atr=2.0
        )
    ))

    bus.publish.assert_not_awaited()


@pytest.fixture(autouse=True)
def _no_past_sells(monkeypatch):

    from core.services.binance_trading_client import BinanceTradingClient

    async def none(self, symbol, start_time_ms):
        return []

    monkeypatch.setattr(BinanceTradingClient, "get_my_trades", none)


@pytest.mark.asyncio
async def test_oco_stays_when_the_sale_would_be_blocked():
    # venda manual do usuário em aberto: cancelar a OCO deixaria sem stop
    trade = _trade()
    agent = PositionManagerAgent(EventBus())
    cancel = AsyncMock()
    sell = AsyncMock()

    with patch.object(
        btc.BinanceTradingClient, "get_open_orders",
        new=AsyncMock(return_value=[{"side": "SELL", "orderListId": -1}])
    ), patch.object(
        btc.BinanceTradingClient, "cancel_order_list", new=cancel
    ), patch.object(
        btc.BinanceTradingClient, "place_market_order", new=sell
    ), patch(
        "core.agents.position_manager_agent.send_alert", new=AsyncMock()
    ):
        closed = await agent._cancel_oco_and_sell(_client(), trade)

    assert closed is False
    cancel.assert_not_awaited()
    sell.assert_not_awaited()


@pytest.mark.asyncio
async def test_router_does_not_sell_when_the_oco_may_be_resting():
    router = ExecutionRouter()
    orders = AsyncMock(return_value={
        "executedQty": "1", "cummulativeQuoteQty": "100"
    })

    with patch(LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "place_market_order", new=orders
    ), patch.object(
        btc.BinanceTradingClient, "place_oco_sell_order",
        new=AsyncMock(side_effect=btc.BinanceTradingError("timeout"))
    ), patch.object(
        btc.BinanceTradingClient, "get_open_orders",
        new=AsyncMock(return_value=[{"side": "SELL", "orderListId": 77}])
    ), patch(
        "core.services.execution_router.send_alert", new=AsyncMock()
    ):
        result = await router.execute(_payload())

    assert result.success is False
    assert orders.await_count == 1  # só a compra
    assert router.blocked_symbols == {"BTCUSDT"}


@pytest.mark.asyncio
async def test_unexpected_sell_error_is_never_retried():
    trade = _trade()
    agent = PositionManagerAgent(EventBus())
    sell = AsyncMock(side_effect=ValueError("resposta malformada"))

    with patch.object(
        btc.BinanceTradingClient, "get_open_orders",
        new=AsyncMock(return_value=[])
    ), patch.object(
        btc.BinanceTradingClient, "place_market_order", new=sell
    ), patch(
        "core.agents.position_manager_agent.send_alert", new=AsyncMock()
    ):
        first = await agent._sell_remainder(_client(), trade, 0.0)
        second = await agent._sell_remainder(_client(), trade, 0.0)

    assert (first, second) == (False, False)
    assert sell.await_count == 1


@pytest.mark.asyncio
async def test_startup_loads_filters_for_open_positions_outside_symbols(monkeypatch):
    from apps.trader import runner

    trades_repository.create_trade(
        user_id=0, symbol="XRPUSDT", action="BUY", entry_price=1.0,
        quantity=10.0, stop_loss=0.9, take_profit=1.2, trailing_stop=0.1
    )
    load = AsyncMock()
    reconcile = AsyncMock()
    monkeypatch.setattr(runner, "load_filters", load, raising=False)
    monkeypatch.setattr(runner, "reconcile_on_startup", reconcile, raising=False)
    monkeypatch.setattr(
        "core.services.exchange_filters.load_filters", load
    )
    monkeypatch.setattr(
        "core.services.startup_reconciler.reconcile_on_startup", reconcile
    )
    monkeypatch.setattr(
        btc.BinanceTradingClient, "get_account_info",
        AsyncMock(return_value={"balances": [{"asset": "USDT", "free": "50"}]})
    )
    monkeypatch.setattr(runner.settings, "MODE", "live")
    monkeypatch.setattr(runner.settings, "LIVE_TRADING_CONFIRMED", True)
    monkeypatch.setattr("core.services.runtime_balance._balance", None)

    await runner._sync_live_account()

    assert "XRPUSDT" in load.await_args.kwargs["symbols"]
    assert "XRPUSDT" in reconcile.await_args.kwargs["symbols"]


def test_paper_balance_follows_pnl_without_counting_it_twice(monkeypatch):
    from apps.trader import runner
    from core.services import runtime_balance

    monkeypatch.setattr(runner.settings, "MODE", "paper")
    monkeypatch.setattr(runtime_balance, "_balance", None)
    monkeypatch.setitem(runner.TRADING_CONFIG, "account_balance", 100.0)
    trade = trades_repository.create_trade(
        user_id=0, symbol="BTCUSDT", action="BUY", entry_price=100.0,
        quantity=1.0, stop_loss=95.0, take_profit=110.0, trailing_stop=2.0
    )
    trades_repository.close_trade(
        trade_id=trade.id, exit_price=110.0, pnl=10.0, reason="TAKE_PROFIT"
    )

    runner._write_portfolio_snapshot()
    runner._write_portfolio_snapshot()

    assert runtime_balance.get_balance() == pytest.approx(110.0)


@pytest.mark.asyncio
async def test_crash_during_buy_keeps_symbol_blocked_after_restart():
    with patch(LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "place_market_order",
        new=AsyncMock(side_effect=KeyboardInterrupt)
    ):
        with pytest.raises(KeyboardInterrupt):
            await ExecutionRouter().execute(_payload())

    # roteador novo = processo reiniciado
    with patch(LIVE, "live"):
        result = await ExecutionRouter().execute(_payload())

    assert result.reason == "SYMBOL_BLOCKED"


@pytest.mark.asyncio
async def test_rejected_buy_leaves_nothing_pending():
    with patch(LIVE, "live"), patch.object(
        btc.BinanceTradingClient, "place_market_order",
        new=AsyncMock(side_effect=btc.BinanceTradingError("x", binance_code=-2010))
    ):
        await ExecutionRouter().execute(_payload())

    assert trades_repository.get_pending() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("lookup, kept", [
    (btc.BinanceTradingError("no order", binance_code=-2013), 0),
    ({"status": "EXPIRED", "executedQty": "0"}, 0),
    ({"status": "FILLED", "executedQty": "1", "orderId": 9}, 1),
    (btc.BinanceTradingError("timeout"), 1),
])
async def test_startup_resolves_pending_buys(lookup, kept):
    from core.services import startup_reconciler

    trades_repository.add_pending(0, "BTCUSDT", 100.0, 1.0, "cb-1")
    side_effect = lookup if isinstance(lookup, Exception) else None

    with patch.object(
        btc.BinanceTradingClient, "get_order_by_client_id",
        new=AsyncMock(return_value=lookup, side_effect=side_effect)
    ), patch(
        "core.services.startup_reconciler.send_alert", new=AsyncMock()
    ) as alert:
        await startup_reconciler._reconcile_pending(_client())

    assert len(trades_repository.get_pending()) == kept
    assert alert.await_count == kept


def test_second_runner_is_refused(monkeypatch):
    from apps.trader import runner

    monkeypatch.setattr("core.utils.runner_pid.read_runner_pid", lambda: -123)
    monkeypatch.setattr(
        "core.services.process_manager_service._is_process_alive",
        lambda pid: True
    )

    with pytest.raises(SystemExit):
        runner._refuse_second_runner()

    monkeypatch.setattr(
        "core.services.process_manager_service._is_process_alive",
        lambda pid: False
    )
    runner._refuse_second_runner()
