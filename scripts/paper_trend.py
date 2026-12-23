"""Acompanhamento em Paper da regra de tendência com tamanho ajustado (BTC e ETH).

Não usa chaves nem envia ordens: lê candles diários públicos, recalcula tudo
desde a data de início e grava runtime/paper_trend.csv. Semanas perdidas são
preenchidas na próxima execução.

Regra, toda segunda (dados até domingo, negociando na abertura):
peso por moeda = 0,5 x (fração dos retornos de 30/90/180 dias que são positivos)
x min(1, 40% / volatilidade anualizada de 30 dias). Só negocia se o peso mudar
mais de 10 pontos. Custo de 0,12% por lado.

    python scripts/paper_trend.py
"""

import csv
import datetime as dt
import json
import math
import statistics
import urllib.request
from pathlib import Path

SYMBOLS = ("BTCUSDT", "ETHUSDT")
START = dt.date(2026, 12, 21)
COST = 0.0012
BAND = 0.10
OUTPUT = Path(__file__).resolve().parents[1] / "runtime" / "paper_trend.csv"


def fetch(symbol, since):
    """{dia: (abertura, fechamento)}; o candle de hoje vem com o preço atual."""
    bars = {}
    begin = int(dt.datetime.combine(since, dt.time(), dt.timezone.utc).timestamp() * 1000)
    while True:
        url = (
            "https://api.binance.com/api/v3/klines"
            f"?symbol={symbol}&interval=1d&startTime={begin}&limit=1000"
        )
        with urllib.request.urlopen(url, timeout=60) as response:
            page = json.load(response)
        for row in page:
            day = dt.datetime.fromtimestamp(row[0] / 1000, dt.timezone.utc).date()
            bars[day] = (float(row[1]), float(row[4]))
        if len(page) < 1000:
            return bars
        begin = page[-1][0] + 1


def target_weight(bars, day):
    """Peso alvo de uma moeda na segunda `day`, usando só dias anteriores."""
    def close(days_back):
        return bars[day - dt.timedelta(days=days_back)][1]

    up = sum(close(1) > close(1 + n) for n in (30, 90, 180))
    closes = [close(n) for n in range(31, 0, -1)]
    returns = [b / a - 1 for a, b in zip(closes, closes[1:])]
    volatility = statistics.stdev(returns) * math.sqrt(365)
    scale = min(1.0, 0.40 / volatility) if volatility else 1.0
    return 0.5 * (up / 3) * scale


def run(data, start):
    """Simula desde `start`. Devolve (linhas semanais, situação mais recente)."""
    days = sorted(d for d in data[SYMBOLS[0]] if d >= start and d in data[SYMBOLS[1]])
    cash, qty = 1.0, dict.fromkeys(SYMBOLS, 0.0)
    hold, rows = None, []

    for day in days:
        if day.weekday() != 0:
            continue
        price = {s: data[s][day][0] for s in SYMBOLS}
        if hold is None:  # comprar e segurar 50/50, na mesma abertura
            hold = {s: 0.5 * (1 - COST) / price[s] for s in SYMBOLS}
        total = cash + sum(qty[s] * price[s] for s in SYMBOLS)
        targets = {s: target_weight(data[s], day) for s in SYMBOLS}
        orders = sorted((targets[s] * total - qty[s] * price[s], s) for s in SYMBOLS)
        for delta, s in orders:  # vendas primeiro
            if abs(delta) <= BAND * total:
                continue
            if delta < 0:
                units = min(qty[s], -delta / price[s])
                qty[s] -= units
                cash += units * price[s] * (1 - COST)
            else:
                spend = min(delta, cash)
                cash -= spend
                qty[s] += spend * (1 - COST) / price[s]
        total = cash + sum(qty[s] * price[s] for s in SYMBOLS)
        rows.append({
            "data": day.isoformat(),
            "preco_btc": price["BTCUSDT"],
            "preco_eth": price["ETHUSDT"],
            "alvo_btc_pct": round(100 * targets["BTCUSDT"], 1),
            "alvo_eth_pct": round(100 * targets["ETHUSDT"], 1),
            "btc_pct": round(100 * qty["BTCUSDT"] * price["BTCUSDT"] / total, 1),
            "eth_pct": round(100 * qty["ETHUSDT"] * price["ETHUSDT"] / total, 1),
            "dinheiro_pct": round(100 * cash / total, 1),
            "saldo_regra": round(1000 * total, 2),
            "saldo_segurar": round(1000 * sum(hold[s] * price[s] for s in SYMBOLS), 2),
        })

    if not rows:
        return rows, None
    last = {s: data[s][days[-1]][1] for s in SYMBOLS}
    now = {
        "data": days[-1].isoformat(),
        "saldo_regra": 1000 * (cash + sum(qty[s] * last[s] for s in SYMBOLS)),
        "saldo_segurar": 1000 * sum(hold[s] * last[s] for s in SYMBOLS),
    }
    return rows, now


def main():
    since = START - dt.timedelta(days=200)
    rows, now = run({s: fetch(s, since) for s in SYMBOLS}, START)
    if not rows:
        print(f"Primeira revisão na primeira segunda-feira a partir de {START}.")
        return

    OUTPUT.parent.mkdir(exist_ok=True)
    with open(OUTPUT, "w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)

    week = rows[-1]
    print(f"Semana de {week['data']}: BTC {week['btc_pct']}%  ETH {week['eth_pct']}%  "
          f"dinheiro {week['dinheiro_pct']}%")
    print(f"Saldo fictício em {now['data']} (início 1000): regra {now['saldo_regra']:.2f}  |  "
          f"comprar e segurar {now['saldo_segurar']:.2f}")
    print(f"Histórico: {OUTPUT}")


if __name__ == "__main__":
    main()
