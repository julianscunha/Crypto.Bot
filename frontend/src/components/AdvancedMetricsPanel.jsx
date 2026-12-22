import { StatCard } from "./StatCard";
import { formatUsd } from "../lib/format";

function toneForRatio(value) {
  if (value == null) return "neutral";
  if (value > 0) return "positive";
  if (value < 0) return "negative";
  return "neutral";
}

export function AdvancedMetricsPanel({ metrics }) {
  if (!metrics || metrics.sample_size === 0) {
    return (
      <div className="empty-state">
        Ainda não há trades fechados suficientes para calcular métricas de risco.
      </div>
    );
  }

  return (
    <div className="advanced-metrics-grid">
      <StatCard
        label="Índice Sharpe"
        value={metrics.sharpe_ratio.toFixed(2)}
        tone={toneForRatio(metrics.sharpe_ratio)}
        sublabel="Retorno por unidade de volatilidade"
      />
      <StatCard
        label="Índice Sortino"
        value={metrics.sortino_ratio.toFixed(2)}
        tone={toneForRatio(metrics.sortino_ratio)}
        sublabel="Retorno por unidade de risco de queda"
      />
      <StatCard
        label="Drawdown máximo"
        value={formatUsd(metrics.max_drawdown)}
        tone={metrics.max_drawdown < 0 ? "negative" : "neutral"}
        sublabel="Do pico ao vale, histórico"
      />
      <StatCard
        label="Fator de lucro"
        value={metrics.profit_factor.toFixed(2)}
        tone={metrics.profit_factor >= 1 ? "positive" : "negative"}
        sublabel="Lucro bruto ÷ perda bruta"
      />
      <StatCard
        label="Ganhos seguidos"
        value={`${metrics.current_win_streak}`}
        sublabel={`Melhor: ${metrics.max_win_streak}`}
        tone={metrics.current_win_streak > 0 ? "positive" : "neutral"}
      />
      <StatCard
        label="Perdas seguidas"
        value={`${metrics.current_loss_streak}`}
        sublabel={`Pior: ${metrics.max_loss_streak}`}
        tone={metrics.current_loss_streak > 0 ? "negative" : "neutral"}
      />
    </div>
  );
}
