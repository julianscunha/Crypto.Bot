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
