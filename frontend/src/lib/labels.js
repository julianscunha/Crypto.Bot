// Códigos do backend -> texto legível. Código desconhecido cai no próprio código.
const REASONS = {
  EXECUTED: "Ordem executada",
  ORDER_FILLED: "Ordem preenchida",
  ATR_NOT_READY: "Volatilidade (ATR) insuficiente",
  INVALID_ATR: "ATR inválido",
  LOW_RR: "Risco/retorno abaixo do mínimo",
  LOW_SIGNAL_STRENGTH: "Sinal fraco",
  EXPOSURE_LIMIT: "Limite de exposição atingido",
  INVALID_POSITION_SIZE: "Tamanho de posição inválido",
  INVALID_RISK_LEVELS: "Stop/alvo inválidos",
  NO_MARKET_DATA: "Sem dados de mercado",
  MARKET_STRUCTURE_WEAK: "Estrutura de mercado fraca",
  DAILY_LOSS_LIMIT_REACHED: "Limite de perda diária atingido",
  DAILY_TRADE_LIMIT_REACHED: "Limite de trades diários atingido",
  TAKE_PROFIT: "Alvo atingido",
  STOP_LOSS: "Stop atingido",
  TRAILING_STOP: "Trailing stop",
  RECONCILED_CLOSED: "Fechado fora do bot",
  RECONCILED_EMERGENCY_CLOSE: "Fechamento de emergência",
};

export function reasonLabel(code) {
  return REASONS[code] ?? code?.replaceAll("_", " ").toLowerCase() ?? "—";
}
