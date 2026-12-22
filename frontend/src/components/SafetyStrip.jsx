import { formatPercent } from "../lib/format";

// ordem = prioridade: o primeiro problema encontrado dá o título
export function safetyState({ offline, halted, unprotected, running, feed, known = true, paper = false }) {
  if (offline) return ["negative", "Sem conexão", "Não dá para saber o estado do bot agora."];
  if (unprotected > 0) return ["negative", "Atenção: posição sem proteção", "Confira na Binance se há ordem de stop para ela."];
  if (halted) return ["warning", "Trading pausado", "Um limite diário foi atingido. Nenhuma posição nova será aberta."];
  if (running === false) return ["warning", "Bot parado", "Nenhum sinal está sendo analisado."];
  if (!feed) return ["warning", "Sem dados de mercado", "O bot não está recebendo preços."];
  if (!known) return ["neutral", "Verificando…", "Ainda lendo o estado do bot e dos limites."];
  if (paper) return ["positive", "Simulação em andamento", "Modo Paper: nenhuma ordem vai para a Binance."];
  return ["positive", "Tudo seguro", "Bot rodando e posições protegidas."];
}

export function SafetyStrip({ offline, runtime, riskStatus, portfolio, openTrades, running, mode, testnet, stale }) {
  const live = mode === "live";
  // dado velho de uma consulta que passou a falhar não sustenta "Tudo seguro"
  const known = !stale && running != null && mode != null && riskStatus != null;
  const unprotected = live ? openTrades.filter((t) => t.protected === false).length : 0;
  const [tone, title, detail] = safetyState({
    offline,
    halted: riskStatus?.trading_halted,
    unprotected,
    running,
    feed: runtime.websocket_connected,
    known,
    paper: mode != null && !live,
  });
  const open = openTrades.length;

  const items = [
    ["Bot", running == null ? "—" : running ? "Rodando" : "Parado"],
    ["Feed de mercado", runtime.websocket_connected ? "Ativo" : "Fora do ar"],
    ["Proteção", mode == null ? "—" : open === 0 ? "Sem posições" : live ? `${open - unprotected} de ${open} com OCO` : "Simulada pelo bot"],
    ["Trades hoje", riskStatus ? `${riskStatus.daily_trade_count} de ${riskStatus.max_daily_trades}` : "—"],
    ["Perda diária", riskStatus ? `${formatPercent(riskStatus.daily_loss_percent)} de ${formatPercent(riskStatus.max_daily_loss_percent)}` : "—"],
    ["Drawdown", formatPercent(portfolio.drawdown)],
    ["Dinheiro", mode == null ? "—" : !live ? "Simulado" : testnet ? "Testnet (fictício)" : "Real"],
  ];

  return (
    <section className={`safety safety--${tone}`} role="status">
      <div>
        <p className="safety__title">{title}</p>
        <p className="safety__detail">{detail}</p>
      </div>
      <dl className="safety__items">
        {items.map(([label, value]) => (
          <div key={label}>
            <dt>{label}</dt>
            <dd>{value}</dd>
          </div>
        ))}
      </dl>
    </section>
  );
}
