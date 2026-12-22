# -*- coding: utf-8 -*-

"""
Histórico de backtest/otimização, gravado igual pelo painel web e pelo
menu CMD (backtest/reports/jobs_history.json).
"""

import json as _json
from pathlib import Path

HISTORY_FILE = (
    Path(__file__).resolve().parents[2]
    / "backtest" / "reports" / "jobs_history.json"
)

MAX_HISTORY = 5


def load_history() -> list:
    try:
        if HISTORY_FILE.exists():
            return _json.loads(HISTORY_FILE.read_text(encoding="utf-8"))
    except Exception:
        pass
    return []


def save_history(entry: dict):
    history = load_history()
    history.insert(0, entry)

    # keep the MAX_HISTORY most recent entries per job type, not
    # MAX_HISTORY total -- truncating the mixed list globally meant
    # running the optimizer 5x wiped backtest's entries out of the
    # file entirely, even though GET /jobs/history already filters
    # by type correctly.
    kept = []
    counts = {}
    for item in history:
        item_type = item.get("type")
        if counts.get(item_type, 0) >= MAX_HISTORY:
            continue
        kept.append(item)
        counts[item_type] = counts.get(item_type, 0) + 1
    history = kept

    try:
        HISTORY_FILE.parent.mkdir(parents=True, exist_ok=True)
        HISTORY_FILE.write_text(
            _json.dumps(history, ensure_ascii=False, indent=2),
            encoding="utf-8"
        )
    except Exception:
        pass


def extract_summary(result, job_type: str) -> dict:
    """Extrai métricas chave do resultado para o histórico."""
    if not result:
        return {}
    try:
        if job_type == "optimizer" and isinstance(result, list) and result:
            best = max(result, key=lambda x: x.get("score", 0))
            p = best.get("params", best)
            m = best.get("metrics", {})
            return {
                "tp": p.get("atr_take_profit_multiplier"),
                "sl": p.get("atr_stop_multiplier"),
                "trailing": p.get("atr_trailing_multiplier"),
                "score": round(best.get("score", 0), 2),
                "winrate": round(m.get("winrate", 0) * 100, 1),
                "pnl": round(m.get("pnl", 0), 2),
            }
        if job_type == "backtest" and isinstance(result, dict):
            return {
                "winrate": round(result.get("winrate", 0) * 100, 1),
                "pnl": round(result.get("pnl", 0), 2),
                "total_trades": result.get("total_trades"),
                "profit_factor": round(result.get("profit_factor", 0), 2),
            }
    except Exception:
        pass
    return {}
