# -*- coding: utf-8 -*-

"""
Configuração pelo terminal. Grava com a mesma função do painel web
(settings_repository.update_settings), com as mesmas travas.
"""

from getpass import getpass

from core.config import settings_repository
from core.services import process_guard

INTERVALS = ("1m", "3m", "5m", "15m", "30m", "1h", "2h", "4h", "1d")

MODES = {
    "1": ("Paper", "simulado, nenhuma ordem sai do computador"),
    "2": ("Testnet", "ordens na Binance Testnet com dinheiro fictício"),
    "3": ("Mainnet", "ORDENS COM DINHEIRO REAL"),
}

CONFIRM_WORDS = {"2": "TESTNET", "3": "DINHEIRO REAL"}


def _ask(prompt):

    try:

        return input(f"  {prompt}: ").strip()

    except (EOFError, KeyboardInterrupt):

        print()

        return ""


def _save(**changes):

    # o bot só lê a configuração ao iniciar
    reason = process_guard.runner_block_reason()

    if reason:

        print(f"  {reason} Pare o bot antes de mudar a configuração.")

        return False

    try:

        settings_repository.update_settings(**changes)

    except settings_repository.SettingsValidationError as error:

        print(f"  Não salvo: {error}")

        return False

    print("  Salvo.")

    return True


def configure_market():

    current = settings_repository.get_settings()

    symbols = _ask(f"Pares separados por vírgula [{current['symbols']}]")
    interval = _ask(
        f"Candles {', '.join(INTERVALS)} [{current['kline_interval']}]"
    )

    print("    1  structure      segue tendência (padrão)")
    print("    2  rsi_reversal   compra quedas fortes; testada em velas de 4h")

    strategy = {"1": "structure", "2": "rsi_reversal"}.get(
        _ask(f"Estratégia [{current['entry_strategy']}]")
    )

    if strategy == current["entry_strategy"]:

        strategy = None

    if strategy:

        # a saída de uma posição aberta depende da estratégia
        reason = process_guard.mode_change_block_reason()

        if reason:

            print(f"  {reason}")

            strategy = None

    if symbols or interval or strategy:

        _save(
            symbols=symbols.upper().replace(" ", "") or None,
            kline_interval=interval.lower() or None,
            entry_strategy=strategy
        )


def configure_mode():

    for key, (name, note) in MODES.items():

        print(f"    {key}  {name:<10}{note}")

    choice = _ask("Modo (Enter cancela)")

    if choice not in MODES:

        return

    reason = process_guard.mode_change_block_reason()

    if reason:

        print(f"  {reason}")

        return

    if choice == "1":

        _save(mode="paper", live_trading_confirmed=False)

        return

    current = settings_repository.get_settings()
    changes = {"mode": "live", "binance_testnet": choice == "2"}
    has_keys = (
        current["binance_api_key_set"] and current["binance_secret_key_set"]
    )

    # Testnet e Mainnet usam chaves diferentes, guardadas no mesmo lugar
    print(f"  Informe as chaves da {MODES[choice][0]} (não aparecem na tela).")

    if has_keys:

        print("  Enter mantém as atuais.")

    try:

        api_key = getpass("  API key: ").strip()
        secret_key = getpass("  Secret key: ").strip()

    except (EOFError, KeyboardInterrupt):

        print()

        return

    if not has_keys and not (api_key and secret_key):

        print("  Sem chaves não dá para operar em Live. Nada mudou.")

        return

    word = CONFIRM_WORDS[choice]

    if _ask(f"{MODES[choice][1]}. Digite {word} para confirmar") != word:

        print("  Nada mudou.")

        return

    _save(
        **changes,
        binance_api_key=api_key or None,
        binance_secret_key=secret_key or None,
        # a trava de dinheiro real só é armada pela escolha da Mainnet
        live_trading_confirmed=choice == "3"
    )
