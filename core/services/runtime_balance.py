# -*- coding: utf-8 -*-

"""
Saldo em runtime — populado no startup do runner com o valor
real da Binance (modo LIVE) ou com o valor do .env (modo PAPER).

Nunca sobrescreve o .env. O RiskAgent lê daqui.
"""

_balance: float | None = None


def set_balance(value: float) -> None:
    global _balance
    _balance = value


def get_balance(fallback: float = 0.0) -> float:
    return _balance if _balance is not None else fallback


# LIVE: base do "patrimônio". O saldo livre já contém o PnL realizado e
# não contém o que está em posição aberta, então não serve como base.
_baseline: float | None = None


def set_baseline(value: float) -> None:
    global _baseline
    _baseline = value


def get_baseline(fallback: float = 0.0) -> float:
    return _baseline if _baseline is not None else fallback
