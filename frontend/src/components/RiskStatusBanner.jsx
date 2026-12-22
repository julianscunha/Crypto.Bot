import { formatUsd, formatPercent } from "../lib/format";
import { reasonLabel } from "../lib/labels";

export function RiskStatusBanner({ riskStatus }) {
  if (!riskStatus) return null;

  if (!riskStatus.trading_halted) {
    return (
      <div className="risk-banner risk-banner--ok" role="status">
        <span className="risk-banner__dot" />
        <span className="risk-banner__text">
          Limites diários ok — {riskStatus.daily_trade_count}/
          {riskStatus.max_daily_trades} trades hoje
          {riskStatus.daily_pnl < 0 && (
            <>
              {" "}· {formatPercent(riskStatus.daily_loss_percent)} de{" "}
              {formatPercent(riskStatus.max_daily_loss_percent)} do limite de
              perda diária usado
            </>
          )}
        </span>
      </div>
    );
  }

  return (
    <div className="risk-banner risk-banner--halted" role="alert">
      <span className="risk-banner__dot" />
      <span className="risk-banner__text">
        <strong>Trading pausado hoje — {reasonLabel(riskStatus.halt_reason)}.</strong> Nenhuma
        posição nova será aberta até o próximo dia UTC.{" "}
        {riskStatus.halt_reason === "DAILY_LOSS_LIMIT_REACHED" && (
          <>
            PnL de hoje: {formatUsd(riskStatus.daily_pnl, { signed: true })} (
            {formatPercent(riskStatus.daily_loss_percent)} de{" "}
            {formatPercent(riskStatus.max_daily_loss_percent)} de limite)
          </>
        )}
        {riskStatus.halt_reason === "DAILY_TRADE_LIMIT_REACHED" && (
          <>
            {riskStatus.daily_trade_count}/{riskStatus.max_daily_trades}{" "}
            trades hoje
          </>
        )}
      </span>
    </div>
  );
}
