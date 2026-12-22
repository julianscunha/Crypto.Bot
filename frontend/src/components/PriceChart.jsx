import { useCallback } from "react";
import { Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";

import { api } from "../api/client";
import { usePolling } from "../hooks/usePolling";
import { formatPrice } from "../lib/format";

const time = (ms) => new Date(ms).toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit" });

export function PriceChart({ symbol, trade }) {
  const fetcher = useCallback(() => api.getKlines(symbol), [symbol]);
  const { data, error } = usePolling(fetcher, 30000);

  if (!data || data.symbol !== symbol) {
    return <div className="empty-state">{error ? "Histórico de preços indisponível." : "Carregando preços…"}</div>;
  }

  const levels = trade
    ? [
        ["Alvo", trade.take_profit, "var(--signal-positive)"],
        ["Entrada", trade.entry_price, "var(--text-secondary)"],
        ["Stop", trade.stop_loss, "var(--signal-negative)"],
      ].filter(([, value]) => value != null)
    : [];
  const values = [...data.candles.map((c) => c.close), ...levels.map(([, v]) => v)];

  return (
    <div role="img" aria-label={`Preço de ${symbol}, último fechamento ${formatPrice(data.candles.at(-1)?.close)}`}>
      <ResponsiveContainer width="100%" height={180}>
        <LineChart data={data.candles} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <XAxis dataKey="time" tickFormatter={time} minTickGap={48} tick={{ fill: "var(--text-tertiary)", fontSize: 11 }} axisLine={{ stroke: "var(--hairline)" }} tickLine={false} />
          <YAxis domain={[Math.min(...values), Math.max(...values)]} tickFormatter={formatPrice} width={64} tick={{ fill: "var(--text-tertiary)", fontSize: 11 }} axisLine={false} tickLine={false} />
          <Tooltip labelFormatter={time} formatter={(v) => [formatPrice(v), "Preço"]} contentStyle={{ background: "var(--bg-panel-raised)", border: "1px solid var(--hairline-strong)", borderRadius: 6 }} />
          {levels.map(([label, value, color]) => (
            <ReferenceLine key={label} y={value} stroke={color} strokeDasharray="5 4" label={{ value: `${label} ${formatPrice(value)}`, fill: color, fontSize: 11, position: "insideTopRight" }} />
          ))}
          <Line dataKey="close" stroke="var(--signal-neutral)" strokeWidth={1.5} dot={false} isAnimationActive={false} />
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
