import { Badge } from "./Badge";
import { reasonLabel } from "../lib/labels";
import {
  formatUsd,
  formatPrice,
  formatQuantity,
  formatDateTime,
  toneForValue,
} from "../lib/format";

export function TradesTable({ trades, variant, live = false }) {
  if (!trades || trades.length === 0) {
    return (
      <div className="empty-state">
        {variant === "open"
          ? "Nenhuma posição aberta. O robô está observando o mercado."
          : "Nenhum trade fechado ainda."}
      </div>
    );
  }

  return (
    <div className="table-scroll">
      <table className="table">
        <thead>
          <tr>
            <th>Par</th>
            <th>Lado</th>
            <th>Entrada</th>
            <th>{variant === "open" ? "Atual" : "Saída"}</th>
            <th>Qtd</th>
            <th>PnL</th>
            {variant === "open" && <th>Stop / Alvo</th>}
            {variant === "open" && <th>Proteção</th>}
            {variant === "closed" && <th>Motivo</th>}
            <th>{variant === "open" ? "Aberto" : "Fechado"}</th>
          </tr>
        </thead>
        <tbody>
          {trades.map((trade) => {
            const pnlValue =
              variant === "open" ? trade.unrealized_pnl : trade.pnl;

            return (
              <tr key={trade.id}>
                <td className="table__symbol">{trade.symbol}</td>
                <td>
                  <Badge tone={trade.action === "BUY" ? "positive" : "negative"}>
                    {trade.action === "BUY" ? "Compra" : "Venda"}
                  </Badge>
                </td>
                <td className="mono">{formatPrice(trade.entry_price)}</td>
                <td className="mono">
                  {formatPrice(
                    variant === "open"
                      ? trade.current_price
                      : trade.current_price,
                  )}
                </td>
                <td className="mono">{formatQuantity(trade.quantity)}</td>
                <td className={`mono tone-${toneForValue(pnlValue)}`}>
                  {formatUsd(pnlValue, { signed: true })}
                </td>
                {variant === "open" && (
                  <td className="mono table__substack">
                    <span className="tone-negative">
                      {formatPrice(trade.stop_loss)}
                    </span>
                    <span className="tone-positive">
                      {formatPrice(trade.take_profit)}
                    </span>
                  </td>
                )}
                {variant === "open" && (
                  <td>
                    {!live ? (
                      <Badge tone="neutral">Pelo bot</Badge>
                    ) : trade.protected ? (
                      <Badge tone="positive">OCO</Badge>
                    ) : (
                      <Badge tone="negative">Sem proteção</Badge>
                    )}
                  </td>
                )}
                {variant === "closed" && (
                  <td>
                    <span className="table__reason">
                      {trade.exit_reason ? reasonLabel(trade.exit_reason) : "—"}
                    </span>
                  </td>
                )}
                <td className="table__time">
                  {formatDateTime(
                    variant === "open" ? trade.created_at : trade.closed_at,
                  )}
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}
