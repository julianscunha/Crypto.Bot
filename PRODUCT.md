# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Quem clona o repositório público e roda o próprio bot, sem conhecê-lo de antemão. O painel fica aberto por horas num computador, também consultado no celular.

## Product Purpose

Bot de trading orientado a eventos para Binance Spot. O objetivo é operar dinheiro real depois de validado na Testnet. De relance, o painel precisa responder:

1. Está seguro? Posições protegidas, limites diários, alertas críticos.
2. O que está fazendo? Sinais analisados e por que entrou ou recusou.
3. Quanto ganhou ou perdeu? PnL do dia e acumulado, desempenho.
4. Como está o preço? Par com entrada, stop e alvo.

## Positioning

Agentes desacoplados (Analyst, Strategy, Risk, Execution, PositionManager) que se comunicam só por um EventBus, com trava explícita para dinheiro real.

## Operating Context

Modos Paper, Live Testnet e Live Mainnet. Áreas do painel: Monitor, Operação, Ferramentas (optimizer e backtest) e Configurações.

## Capabilities and Constraints

- Interface em português do Brasil. Quem chega não conhece o bot: estados e termos precisam se explicar.
- Ordens reais em mainnet exigem `MODE=live`, `BINANCE_TESTNET=false` e `LIVE_TRADING_CONFIRMED=true`.
- React + Vite; a API é FastAPI. Hoje a API não expõe histórico de preços para gráfico.
- Uma conta Binance por instância.

## Brand Commitments

Nome Crypto.Bot. Direção escolhida: ferramenta de operação (referências Linear e Grafana), temas claro e escuro.

## Evidence on Hand

Validação na Testnet em 2026-12-22 (reconciliação de posições). Sem histórico de resultados com dinheiro real: não inventar desempenho.

## Product Principles

1. Segurança antes de desempenho: posição desprotegida ou bot parado aparece primeiro.
2. Toda decisão do bot tem um motivo legível.
3. Nada de número sem contexto, nem área vazia sem explicar o que vai aparecer ali.

## Accessibility & Inclusion

WCAG 2.1 AA (inferido, não confirmado).
