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


def test_runner_refuses_to_start_without_balance(monkeypatch):
    from apps.trader import runner

    async def report():
        return {"allowed": False, "reason": "sem saldo", "shortfall": 1.0}

    monkeypatch.setattr(
        "core.services.startup_balance_service.build_startup_balance_report",
        report
    )

    with pytest.raises(SystemExit, match="sem saldo"):
        runner._require_balance()


def test_runner_starts_when_only_the_price_lookup_failed(monkeypatch):
    from apps.trader import runner

    async def report():
        return {"allowed": False, "reason": "rede", "shortfall": 0.0}

    monkeypatch.setattr(
        "core.services.startup_balance_service.build_startup_balance_report",
        report
    )

    runner._require_balance()
