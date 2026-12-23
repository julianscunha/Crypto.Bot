# -*- coding: utf-8 -*-

"""PnL real das saídas em LIVE."""

import asyncio
from datetime import datetime
from types import SimpleNamespace

from core.services.startup_reconciler import real_exit

TRADE = SimpleNamespace(
    symbol="DOGEUSDT", entry_price=1.0, quantity=100.0, created_at=datetime(2026, 1, 1)
)


class Client:

    def __init__(self, fills):
        self.fills = fills

    async def get_my_trades(self, symbol, start_time_ms):
        if isinstance(self.fills, Exception):
            raise self.fills
        return self.fills


def fill(qty, price, buyer=False, fee="0.05"):
    return {"qty": str(qty), "quoteQty": str(qty * price), "commission": fee,
            "commissionAsset": "USDT", "isBuyer": buyer}


def run(fills):
    return asyncio.run(real_exit(Client(fills), TRADE, 9.0, 800.0))


def test_usa_preco_medio_e_comissao_das_vendas():
    price, pnl = run([fill(100, 1.0, buyer=True), fill(60, 1.1), fill(40, 1.2)])
    assert round(price, 4) == 1.14
    assert round(pnl, 4) == 13.9


def test_venda_incompleta_ou_erro_mantem_estimativa():
    assert run([fill(50, 1.1)]) == (9.0, 800.0)
    assert run(RuntimeError("sem rede")) == (9.0, 800.0)


class SellClient:

    def __init__(self, order):
        self.order = order
        self.sells = []

    async def get_order_by_client_id(self, symbol, client_order_id):
        return self.order

    async def get_open_orders(self, symbol=None):
        return []

    async def get_my_trades(self, symbol, start_time_ms):
        return []

    async def place_market_order(self, **order):
        self.sells.append(order)
        raise TimeoutError("sem resposta")


def _agent():
    from core.agents.position_manager_agent import PositionManagerAgent
    from core.bus.event_bus import EventBus
    agent = PositionManagerAgent(EventBus())
    saved = {}
    agent.positions = SimpleNamespace(
        set_exit_state=saved.__setitem__, get_open_trades=lambda user_id: []
    )
    return agent, saved


def test_venda_sem_resposta_sobrevive_ao_restart_e_nao_repete():
    trade = SimpleNamespace(id=1, user_id=0, symbol="DOGEUSDT", quantity=100.0,
                            entry_price=1.0, created_at=datetime(2026, 1, 1))
    agent, saved = _agent()
    client = SellClient({"status": "NEW"})

    assert asyncio.run(agent._sell_remainder(client, trade, 0.0)) is False

    # "restart": agente novo, estado vindo do banco
    trade.exit_state = saved[1]
    restarted, _ = _agent()
    restarted._restore(trade)

    assert asyncio.run(restarted._sell_remainder(client, trade, 0.0)) is False
    assert len(client.sells) == 1

    # a Binance confirma que a venda saiu: fecha sem vender de novo
    client.order = {"status": "FILLED", "executedQty": "100"}

    assert asyncio.run(restarted._sell_remainder(client, trade, 0.0)) is True
    assert len(client.sells) == 1


def test_estado_antigo_do_banco_nao_volta_por_cima_da_memoria():
    # gravação final falhou: o banco ainda diz "venda sem desfecho"
    trade = SimpleNamespace(id=1, exit_state='{"unknown": {"id": "x", "at": 0}}')
    agent, _ = _agent()

    agent._restore(trade)
    del agent._unknown_sell[1]
    agent._restore(trade)

    assert agent._unknown_sell == {}


def test_live_sem_oco_registrada_nao_marca_como_fechada(monkeypatch):
    from core.config.settings import settings
    monkeypatch.setattr(settings, "MODE", "live")

    agent, _ = _agent()
    closed = []
    agent.positions.close_trade = lambda **kwargs: closed.append(kwargs)
    trade = SimpleNamespace(id=1, symbol="DOGEUSDT", order_list_id=None, unrealized_pnl=-1.0)

    asyncio.run(agent._close_position(trade, 0.5, "STOP_LOSS", -1.0, "ERROR"))

    assert closed == []
