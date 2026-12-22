import { usePolling } from "../hooks/usePolling";
import { api, ApiError } from "../api/client";
import { Panel } from "../components/Panel";
import { StatCard } from "../components/StatCard";
import { Badge } from "../components/Badge";
import { TradesTable } from "../components/TradesTable";
import { PnlChart } from "../components/PnlChart";
import { EventLog } from "../components/EventLog";
import { RiskStatusBanner } from "../components/RiskStatusBanner";
import { AdvancedMetricsPanel } from "../components/AdvancedMetricsPanel";
import {
  formatUsd,
  formatPercent,
  formatUptime,
  toneForValue,
} from "../lib/format";

export function Dashboard() {
  const { data, error, isLoading } = usePolling(api.getDashboard, 3000);
  const { data: riskStatus } = usePolling(api.getRiskStatus, 5000);
  const { data: advancedMetrics } = usePolling(api.getAdvancedMetrics, 5000);

  if (isLoading && !data) {
    return <div className="loading-state">Conectando ao motor…</div>;
  }

  if (error && !data) {
    return (
      <div className="error-state">
        <h2>Não foi possível conectar à API</h2>
        <p>
          {error instanceof ApiError
            ? error.message
            : "Ocorreu um erro inesperado."}
        </p>
        <p className="error-state__hint">
          Inicie com <code>uvicorn apps.api.main:app</code> ou use a opção Full
          Stack do launcher.
        </p>
      </div>
    );
  }

  const { runtime, metrics, portfolio, open_trades, recent_closed_trades } =
    data;

  return (
    <div className="dashboard">
      <header className="dashboard__header">
        <div>
          <h1 className="dashboard__title">Monitor</h1>
        </div>
        <div className="dashboard__header-meta">
          <Badge tone={runtime.websocket_connected ? "positive" : "negative"}>
            {runtime.websocket_connected ? "Feed de mercado ativo" : "Feed fora do ar"}
          </Badge>
          <span className="mono dashboard__uptime">
            ativo há {formatUptime(runtime.uptime_seconds)}
          </span>
        </div>
      </header>

      {error && (
        <div className="risk-banner risk-banner--halted" role="alert">
          <span className="risk-banner__dot" />
          <span className="risk-banner__text">
            <strong>Sem conexão com a API.</strong> Os dados abaixo podem estar desatualizados.
          </span>
        </div>
      )}

      <RiskStatusBanner riskStatus={riskStatus} />

      <section className="stat-grid">
        <StatCard
          label="Patrimônio"
          value={formatUsd(portfolio.equity)}
          sublabel={`Saldo ${formatUsd(portfolio.balance)}`}
        />
        <StatCard
          label="PnL total"
          value={formatUsd(portfolio.total_pnl, { signed: true })}
          tone={toneForValue(portfolio.total_pnl)}
          sublabel={`Realizado ${formatUsd(portfolio.realized_pnl, {
            signed: true,
          })}`}
        />
        <StatCard
          label="Drawdown"
          value={formatPercent(portfolio.drawdown)}
          tone={portfolio.drawdown > 0 ? "warning" : "neutral"}
          sublabel={`Exposição ${formatUsd(portfolio.exposure)}`}
        />
        <StatCard
          label="Taxa de acerto"
          value={formatPercent(metrics.winrate, { decimals: 1 })}
          sublabel={`${metrics.winning_trades} ganhos / ${metrics.losing_trades} perdas`}
        />
        <StatCard
          label="Posições abertas"
          value={portfolio.open_positions}
          sublabel={`${active(runtime.active_symbols)}`}
        />
        <StatCard
          label="Expectativa"
          value={formatUsd(metrics.expectancy, { signed: true })}
          tone={toneForValue(metrics.expectancy)}
          sublabel={`${metrics.total_trades} trades no total`}
        />
      </section>

      <section className="dashboard__grid">
        <Panel
          title="Trades abertos"
          className="dashboard__span-2"
        >
          <TradesTable trades={open_trades} variant="open" />
        </Panel>

        <Panel title="Atividade de sinais">
          <EventLog runtime={runtime} />
        </Panel>

        <Panel
          title="Trades fechados recentes"
          className="dashboard__span-2"
        >
          <TradesTable trades={recent_closed_trades} variant="closed" />
        </Panel>

        <Panel title="PnL por trade">
          <PnlChart trades={recent_closed_trades} />
        </Panel>

        <Panel
          title="Desempenho ajustado ao risco"
          className="dashboard__span-3"
        >
          <AdvancedMetricsPanel metrics={advancedMetrics} />
        </Panel>
      </section>
    </div>
  );
}

function active(symbols) {
  if (!symbols || symbols.length === 0) return "Nenhum par ativo";
  return symbols.join(" · ");
}
