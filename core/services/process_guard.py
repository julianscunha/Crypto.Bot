# -*- coding: utf-8 -*-

"""
Regras de convivência entre o bot e as ferramentas, valendo igual para
o menu CMD e o painel web: um bot por vez, uma ferramenta por vez, e
nunca os dois juntos (dividem banco, relatórios e CPU).
"""

import atexit
import os

from core.utils import runner_pid

TOOL_PID_FILE = runner_pid.RUNNER_PID_FILE.with_name("tool.pid")


def _alive(pid) -> bool:

    from core.services.process_manager_service import _is_process_alive

    return bool(pid) and pid != os.getpid() and _is_process_alive(pid)


def _tool_pid():

    try:

        return int(TOOL_PID_FILE.read_text().strip())

    except (OSError, ValueError):

        return None


def runner_block_reason() -> str | None:

    pid = runner_pid.read_runner_pid()

    if _alive(pid):

        return f"O bot já está em execução (PID {pid})."

    if _alive(_tool_pid()):

        return "Aguarde o optimizer/backtest terminar antes de iniciar o bot."

    return None


def lock_runner():
    """
    Trava do sistema operacional, liberada sozinha se o processo morrer.
    Fecha a corrida entre CLI e web, que o arquivo de PID não cobre.
    Devolve o arquivo (manter aberto) ou None se outro bot a tem.
    """

    path = runner_pid.RUNNER_PID_FILE.with_name("runner.lock")
    path.parent.mkdir(parents=True, exist_ok=True)
    handle = open(path, "a")

    try:

        if os.name == "nt":

            import msvcrt
            msvcrt.locking(handle.fileno(), msvcrt.LK_NBLCK, 1)

        else:

            import fcntl
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)

    except OSError:

        handle.close()

        return None

    return handle


def tool_block_reason() -> str | None:

    if _alive(runner_pid.read_runner_pid()):

        return "O bot está em execução. Pare o bot antes de rodar o optimizer ou backtest."

    if _alive(_tool_pid()):

        return "Já existe um optimizer/backtest em execução. Aguarde terminar."

    return None


def _trades():

    # o menu e o Runner podem chegar aqui antes de o banco existir
    from data.storage.database import init_db
    from data.storage.repositories.trades_repository import trades_repository

    init_db()

    return trades_repository


def has_position_to_manage() -> bool:

    # com posição ou compra pendente o bot precisa subir mesmo sem saldo
    # livre: o dinheiro está na posição, que depende dele para sair
    trades = _trades()

    return bool(trades.get_open_trades(user_id=0) or trades.get_pending())


def mode_change_block_reason() -> str | None:

    # trocar de modo reinicia o bot e deixaria a posição sem acompanhamento;
    # uma compra pendente só pode ser conferida no ambiente onde foi enviada
    trades = _trades()
    total = len(trades.get_open_trades(user_id=0)) + len(trades.get_pending())

    if total:

        return (
            "Cannot switch modes while a position is open. "
            f"Close the {total} open or unconfirmed position(s) first, then try again."
        )

    return None


def balance_block_reason(report: dict) -> str | None:

    # checagem do "iniciar bot", igual no menu e no painel. Com posição
    # ou compra pendente o bot sobe mesmo sem saldo livre
    if report["allowed"] or has_position_to_manage():

        return None

    return report["reason"] or "Saldo insuficiente para iniciar o bot."


def claim_tool():

    reason = tool_block_reason()

    if reason:

        raise SystemExit(reason)

    TOOL_PID_FILE.parent.mkdir(parents=True, exist_ok=True)
    TOOL_PID_FILE.write_text(str(os.getpid()))
    atexit.register(TOOL_PID_FILE.unlink, missing_ok=True)
