# -*- coding: utf-8 -*-

from core.config.settings import (
    settings
)

from core.config.trading_config import (
    positive_float
)

STRATEGY_CONFIG = {

    "entry_strategy":

        str(getattr(settings, "ENTRY_STRATEGY", "structure")).strip().lower(),

    # rsi_reversal: compra com RSI abaixo de rsi_entry, vende quando
    # passa de rsi_exit; o take profit largo é só rede de segurança
    "rsi_entry": 20.0,
    "rsi_exit": 50.0,
    "rsi_stop_atr": 4.0,
    "rsi_take_profit_atr": 8.0,

    "minimum_signal_strength":

        positive_float(

            getattr(
                settings,
                "MINIMUM_SIGNAL_STRENGTH",
                0.50
            ),

            0.50
        )
}
