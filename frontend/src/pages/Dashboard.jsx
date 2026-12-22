import { useState } from "react";
import { usePolling } from "../hooks/usePolling";
import { api, ApiError } from "../api/client";
import { Panel } from "../components/Panel";
import { StatCard } from "../components/StatCard";
import { TradesTable } from "../components/TradesTable";
import { PnlChart } from "../components/PnlChart";
import { EventLog } from "../components/EventLog";
import { RiskStatusBanner } from "../components/RiskStatusBanner";
import { SafetyStrip } from "../components/SafetyStrip";
import { PriceChart } from "../components/PriceChart";
import { AdvancedMetricsPanel } from "../components/AdvancedMetricsPanel";
import {
  formatUsd,
  formatPercent,
  formatUptime,
  toneForValue,
} from "../lib/format";

export function Dashboard() {
  const { data, error, isLoading } = usePolling(api.getDashboard, 3000);
  const [pickedSymbol, setPickedSymbol] = useState(null);
  const { data: riskStatus, error: riskError } = usePolling(api.getRiskStatus, 5000);
  const { data: advancedMetrics } = usePolling(api.getAdvancedMetrics, 5000);
  const { data: runner, error: runnerError } = usePolling(api.getRunnerStatus, 5000);
  const { data: health, error: healthError } = usePolling(api.getHealth, 10000);
  const { data: settings } = usePolling(api.getSettings, 60000);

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

  const symbols = settings?.symbols?.split(",").map((p) => p.trim()).filter(Boolean) ?? [];
  const chartSymbol = pickedSymbol ?? open_trades[0]?.symbol ?? symbols[0];
  const chartTrade = open_trades.find((t) => t.symbol === chartSymbol);

  return (
    <div className="dashboard">
      <header className="dashboard__header">
        <div>
          <h1 className="dashboard__title">Monitor</h1>
        </div>
        <div className="dashboard__header-meta">
          <span className="mono dashboard__uptime">
            ativo há {formatUptime(runtime.uptime_seconds)}
          </span>
        </div>
      </header>

      <SafetyStrip
        offline={Boolean(error)}
        stale={Boolean(riskError || runnerError || healthError)}
        runtime={runtime}
        riskStatus={riskStatus}
        portfolio={portfolio}
        openTrades={open_trades}
        running={runner?.running}
        mode={health?.mode}
        testnet={health?.testnet}
      />

      {error && (
        <div className="risk-banner risk-banner--halted" role="alert">
          <span className="risk-banner__dot" />
          <span className="risk-banner__text">
            <strong>Sem conexão com a API.</strong> Os dados abaixo podem estar desatualizados.
          </span>
        </div>
      )}

      {riskStatus?.trading_halted && <RiskStatusBanner riskStatus={riskStatus} />}

      <section className="stat-grid">
        <StatCard
          label="Patrimônio"
          value={formatUsd(portfolio.equity)}
          sublabel={`Saldo registrado pelo bot ${formatUsd(portfolio.balance)}`}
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
          label="PnL hoje"
          value={formatUsd(riskStatus?.daily_pnl, { signed: true })}
          tone={toneForValue(riskStatus?.daily_pnl)}
          sublabel="Resultado realizado no dia"
        />
        <StatCard
          label="Taxa de acerto"
          value={formatPercent(metrics.winrate, { decimals: 1 })}
          sublabel={`${metrics.winning_trades} ganhos / ${metrics.losing_trades} perdas`}
        />
        <StatCard
          label="Posições abertas"
          value={portfolio.open_positions}
          sublabel={`Monitorando ${active(runtime.active_symbols)}`}
        />
        <StatCard
          label="Expectativa"
          value={formatUsd(metrics.expectancy, { signed: true })}
          tone={toneForValue(metrics.expectancy)}
          sublabel={`${metrics.total_trades} ${metrics.total_trades === 1 ? "trade" : "trades"} no total`}
        />
      </section>

      <section className="dashboard__grid">
        <Panel title="Posições abertas" className="dashboard__span-3">
          <TradesTable trades={open_trades} variant="open" live={health?.mode === "live"} />
        </Panel>

        <Panel
          title={chartSymbol ? `Preço · ${chartSymbol}` : "Preço"}
          className="dashboard__span-2"
          action={symbols.length > 1 && (
            <select className="input input--compact" aria-label="Par do gráfico" value={chartSymbol} onChange={(e) => setPickedSymbol(e.target.value)}>
              {symbols.map((p) => <option key={p}>{p}</option>)}
            </select>
          )}
        >
          {chartSymbol ? (
            <PriceChart symbol={chartSymbol} trade={chartTrade} />
          ) : (
            <div className="empty-state">Escolha um par em Configurações para ver o preço.</div>
          )}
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
  if (!symbols || symbols.length === 0) return "nenhum par";
  return symbols.join(" · ");
}
