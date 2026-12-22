# -*- coding: utf-8 -*-

import pytest

from core.config import settings_repository
from core.services import process_guard
from data.storage.repositories.trades_repository import trades_repository
from scripts.bootstrap import config_menu


@pytest.fixture
def saved(monkeypatch):
    calls = []
    monkeypatch.setattr(
        settings_repository, "update_settings", lambda **kw: calls.append(kw)
    )
    monkeypatch.setattr(
        settings_repository, "get_settings",
        lambda: {"binance_api_key_set": True, "binance_secret_key_set": True}
    )
    monkeypatch.setattr(process_guard, "runner_block_reason", lambda: None)
    monkeypatch.setattr(config_menu, "getpass", lambda _: "")
    return calls


def _answers(monkeypatch, *values):
    answers = iter(values)
    monkeypatch.setattr("builtins.input", lambda _: next(answers))


def test_mainnet_needs_the_exact_words(monkeypatch, saved):
    _answers(monkeypatch, "3", "s")
    config_menu.configure_mode()
    assert saved == []

    _answers(monkeypatch, "3", "DINHEIRO REAL")
    config_menu.configure_mode()
    assert saved[0]["mode"] == "live"
    assert saved[0]["binance_testnet"] is False
    assert saved[0]["live_trading_confirmed"] is True


def test_testnet_does_not_arm_real_money(monkeypatch, saved):
    _answers(monkeypatch, "2", "TESTNET")
    config_menu.configure_mode()
    assert saved[0]["live_trading_confirmed"] is False


def test_pending_buy_locks_mode_and_lets_bot_start():
    assert process_guard.has_position_to_manage() is False
    trades_repository.add_pending(0, "BTCUSDT", 100.0, 1.0, "cb-1")
    assert process_guard.has_position_to_manage() is True
    assert process_guard.mode_change_block_reason()


def test_mode_is_locked_while_a_position_is_open(monkeypatch, saved):
    trades_repository.create_trade(
        user_id=0, symbol="BTCUSDT", action="BUY", entry_price=100.0,
        quantity=1.0, stop_loss=95.0, take_profit=110.0, trailing_stop=2.0
    )
    _answers(monkeypatch, "1")
    config_menu.configure_mode()
    assert saved == []


@pytest.mark.parametrize("bad", [
    {"symbols": "BTC USDT"},
    {"symbols": "BTCUSDT,"},
    {"kline_interval": "7m"},
])
def test_web_and_cli_reject_bad_market_values(bad):
    with pytest.raises(settings_repository.SettingsValidationError):
        settings_repository.update_settings(**bad)
