# -*- coding: utf-8 -*-

"""RSI de Wilder, atualizado a cada vela fechada (estratégia rsi_reversal)."""

from collections import defaultdict

PERIOD = 14

# antes disso a média de Wilder ainda depende demais do ponto de partida
WARMUP_CANDLES = 50


class RsiService:

    def __init__(self):

        self.state = defaultdict(dict)

    def update(self, user_id: int, symbol: str, close: float):

        state = self.state[(user_id, symbol)]
        previous = state.get("close")
        state["close"] = close

        if previous is None:

            state.update(gain=0.0, loss=0.0, count=0)

            return

        delta = close - previous
        state["gain"] += (max(delta, 0.0) - state["gain"]) / PERIOD
        state["loss"] += (max(-delta, 0.0) - state["loss"]) / PERIOD
        state["count"] += 1

    def value(self, user_id: int, symbol: str) -> float | None:

        state = self.state.get((user_id, symbol))

        if not state or state["count"] < WARMUP_CANDLES:

            return None

        total = state["gain"] + state["loss"]

        return 100.0 * state["gain"] / total if total else 50.0

    def reset(self):

        self.state.clear()


rsi_service = RsiService()
