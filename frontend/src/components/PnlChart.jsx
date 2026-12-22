import {
  ResponsiveContainer,
  BarChart,
  Bar,
  Cell,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
  ReferenceLine,
} from "recharts";
import { formatUsd } from "../lib/format";

function CustomTooltip({ active, payload }) {
  if (!active || !payload || !payload.length) return null;
  const point = payload[0].payload;
  return (
    <div className="chart-tooltip">
      <span className="chart-tooltip__symbol">{point.symbol}</span>
      <span
        className={`mono chart-tooltip__pnl ${
          point.pnl >= 0 ? "tone-positive" : "tone-negative"
        }`}
      >
        {formatUsd(point.pnl, { signed: true })}
      </span>
    </div>
  );
}

export function PnlChart({ trades }) {
  if (!trades || trades.every((t) => !t.pnl)) {
    return <div className="empty-state">Ainda não há trades com ganho ou perda para o gráfico.</div>;
  }

  const data = trades.map((trade, index) => ({
    index: index + 1,
    symbol: trade.symbol,
    pnl: trade.pnl,
  }));

  const maxAbs = Math.max(...data.map((d) => Math.abs(d.pnl)), 0.0001);
  const domainPadding = maxAbs * 1.3;

  return (
    <div role="img" aria-label={`PnL dos últimos ${data.length} trades; valores na tabela de trades fechados.`}>
    <ResponsiveContainer width="100%" height={180}>
      <BarChart data={data} margin={{ top: 8, right: 8, left: 8, bottom: 0 }}>
        <CartesianGrid stroke="var(--hairline)" vertical={false} />
        <XAxis
          dataKey="index"
          tick={{ fill: "var(--text-tertiary)", fontSize: 11 }}
          axisLine={{ stroke: "var(--hairline)" }}
          tickLine={false}
        />
        <YAxis
          domain={[-domainPadding, domainPadding]}
          tick={{ fill: "var(--text-tertiary)", fontSize: 11 }}
          axisLine={false}
          tickLine={false}
          width={56}
          tickFormatter={(v) => formatUsd(v)}
        />
        <ReferenceLine y={0} stroke="var(--hairline-strong)" />
        <Tooltip content={<CustomTooltip />} cursor={{ fill: "var(--accent-dim)" }} />
        <Bar dataKey="pnl" radius={[1, 1, 1, 1]} minPointSize={2}>
          {data.map((entry, idx) => (
            <Cell key={idx} fill={entry.pnl >= 0 ? "var(--signal-positive)" : "var(--signal-negative)"} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
    </div>
  );
}
