# -*- coding: utf-8 -*-

import pandas as pd

from core.bus.event_bus import EventBus

from core.agents.analyst_agent import AnalystAgent
from core.agents.strategy_agent import StrategyAgent
from core.agents.risk_agent import RiskAgent
from core.agents.execution_agent import ExecutionAgent
from core.agents.position_manager_agent import PositionManagerAgent

from core.contracts.messages import (
    MarketDataMessage,
    MarketDataPayload
)

from data.storage.database import init_db
from core.config.settings import settings
from core.config.trading_config import TRADING_CONFIG

# limites medidos no relógio real: meses de replay contariam como um único dia
WALL_CLOCK_LIMITS = (
    "enable_daily_trade_limit",
    "enable_daily_loss_limit",
    "enable_signal_cooldown",
)


class ReplayEngine:

    def __init__(
        self,
        csv_path: str,
        user_id: int = 999
    ):

        self.csv_path = csv_path

        self.user_id = user_id

        self.bus = EventBus()

        init_db()

        AnalystAgent(self.bus)

        StrategyAgent(self.bus)

        RiskAgent(self.bus)

        ExecutionAgent(self.bus)

        PositionManagerAgent(self.bus)

    async def replay(self):

        # NUNCA remover: sem isso, um .env com MODE=live faz o backtest
        # e o otimizador enviarem ordens reais à exchange.
        mode = settings.MODE
        limits = {key: TRADING_CONFIG[key] for key in WALL_CLOCK_LIMITS if key in TRADING_CONFIG}

        settings.MODE = "paper"
        TRADING_CONFIG.update({key: False for key in WALL_CLOCK_LIMITS})

        try:

            await self._replay()

        finally:

            settings.MODE = mode

            for key in WALL_CLOCK_LIMITS:
                TRADING_CONFIG.pop(key, None)

            TRADING_CONFIG.update(limits)

    async def _replay(self):

        df = pd.read_csv(
            self.csv_path
        )

        for _, row in df.iterrows():

            payload = (
                MarketDataPayload(
                    user_id=self.user_id,
                    symbol=row["symbol"],
                    open=row["open"],
                    high=row["high"],
                    low=row["low"],
                    close=row["close"],
                    volume=row["volume"]
                )
            )

            message = (
                MarketDataMessage(
                    sender="ReplayEngine",
                    payload=payload
                )
            )

            await self.bus.publish(
                message
            )
