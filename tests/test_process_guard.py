# -*- coding: utf-8 -*-

import pytest

from core.services import process_guard


@pytest.mark.parametrize("runner, tool, can_start_runner, can_start_tool", [
    (None, None, True, True),
    (111, None, False, False),
    (None, 222, False, False),
])
def test_same_rules_for_bot_and_tools(
    tmp_path, monkeypatch, runner, tool, can_start_runner, can_start_tool
):
    lock = tmp_path / "tool.pid"
    if tool:
        lock.write_text(str(tool))
    monkeypatch.setattr(process_guard, "TOOL_PID_FILE", lock)
    monkeypatch.setattr(process_guard.runner_pid, "read_runner_pid", lambda: runner)
    monkeypatch.setattr(process_guard, "_alive", lambda pid: pid is not None)

    assert (process_guard.runner_block_reason() is None) is can_start_runner
    assert (process_guard.tool_block_reason() is None) is can_start_tool


def test_menu_does_not_start_the_bot_without_balance(monkeypatch):
    from scripts.bootstrap import launcher

    async def report():
        return {"allowed": False, "reason": "sem saldo"}

    monkeypatch.setattr(
        "core.services.startup_balance_service.build_startup_balance_report",
        report
    )
    started = []
    monkeypatch.setattr(launcher, "run_process", started.append)

    launcher.start_runner()

    assert started == []


def test_open_position_lets_the_bot_start_without_balance():
    from data.storage.repositories.trades_repository import trades_repository

    report = {"allowed": False, "reason": "sem saldo"}
    assert process_guard.balance_block_reason(report) == "sem saldo"

    trades_repository.add_pending(0, "BTCUSDT", 100.0, 1.0, "cb-1")
    assert process_guard.balance_block_reason(report) is None


def test_so_um_runner_consegue_a_trava(tmp_path, monkeypatch):

    from core.services import process_guard

    monkeypatch.setattr(process_guard.runner_pid, "RUNNER_PID_FILE", tmp_path / "runner.pid")

    first = process_guard.lock_runner()

    assert first
    assert process_guard.lock_runner() is None

    first.close()

    second = process_guard.lock_runner()

    assert second
    second.close()
