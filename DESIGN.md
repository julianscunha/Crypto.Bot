---
name: Crypto.Bot
description: Console de operação de um bot de trading Binance Spot, com temas claro e escuro.
colors:
  accent: "#4c6fe0"
  accent-hover: "#4264cf"
  on-accent: "#ffffff"
  canvas: "#111214"
  panel: "#17181b"
  panel-raised: "#222429"
  input-bg: "#131416"
  hairline: "#2a2c31"
  hairline-strong: "#3b3e45"
  text-primary: "#e8e9ec"
  text-secondary: "#a9adb6"
  text-tertiary: "#8d919b"
  signal-positive: "#4cc38a"
  signal-negative: "#f2767a"
  signal-warning: "#e2a84a"
  signal-neutral: "#7c99f0"
  on-negative: "#240a0b"
typography:
  body:
    fontFamily: "system-ui, -apple-system, \"Segoe UI Variable Text\", \"Segoe UI\", Roboto, sans-serif"
    fontSize: "13px"
    fontWeight: 400
    lineHeight: 1.5
  label:
    fontFamily: "system-ui, -apple-system, \"Segoe UI Variable Text\", \"Segoe UI\", Roboto, sans-serif"
    fontSize: "12px"
    fontWeight: 500
  title:
    fontFamily: "system-ui, -apple-system, \"Segoe UI Variable Text\", \"Segoe UI\", Roboto, sans-serif"
    fontSize: "13px"
    fontWeight: 600
  metric:
    fontFamily: "system-ui, -apple-system, \"Segoe UI Variable Text\", \"Segoe UI\", Roboto, sans-serif"
    fontSize: "18px"
    fontWeight: 600
  headline:
    fontFamily: "system-ui, -apple-system, \"Segoe UI Variable Text\", \"Segoe UI\", Roboto, sans-serif"
    fontSize: "22px"
    fontWeight: 650
rounded:
  base: "6px"
  full: "50%"
components:
  button-primary:
    backgroundColor: "{colors.accent}"
    textColor: "{colors.on-accent}"
    rounded: "{rounded.base}"
    padding: "9px 18px"
  button-primary-hover:
    backgroundColor: "{colors.accent-hover}"
  button-secondary:
    backgroundColor: "{colors.panel-raised}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.base}"
    padding: "9px 18px"
  button-danger:
    backgroundColor: "{colors.signal-negative}"
    textColor: "{colors.on-negative}"
    rounded: "{rounded.base}"
    padding: "9px 18px"
  input:
    backgroundColor: "{colors.input-bg}"
    textColor: "{colors.text-primary}"
    rounded: "{rounded.base}"
    padding: "9px 12px"
  panel:
    backgroundColor: "{colors.panel}"
    rounded: "{rounded.base}"
---

# Design System: Crypto.Bot

## Overview
**Creative North Star: "O Console Silencioso"**

O painel é uma ferramenta de operação, não um site de marketing. Quem o abre quer saber, sem esforço, se o dinheiro está protegido, e só depois o que o bot faz e quanto ganhou ou perdeu. A tela inteira é cinza neutro com hairlines finas; a cor entra apenas para dizer alguma coisa: um azul para a ação principal e três tons de estado para positivo, alerta e negativo. Números aparecem em tamanho moderado e com alinhamento tabular, sempre acompanhados do rótulo e, quando necessário, de uma linha explicando o que significam.

A tela não abre com uma fileira de cartões de métrica. A primeira coisa é a faixa de segurança, que diz "Tudo seguro" ou o problema mais urgente, seguida pelas seis leituras de estado em linha. Métricas e posições abertas vêm depois, e o gráfico é pequeno e ao lado dos sinais, porque a pergunta de quem acompanha por horas é o estado, não a curva.

Os temas claro e escuro têm a mesma hierarquia. Nada de sombra decorativa, gradiente ou ilustração: profundidade vem de uma diferença tonal entre fundo, painel e painel elevado, separada por bordas de 1px.

**Key Characteristics:**
- Cinza neutro em três níveis de superfície, com hairlines de 1px como estrutura principal.
- Um único azul de ação; cores de estado só quando há estado.
- Fonte do sistema em todos os papéis, com números tabulares.
- Raio único de 6px; formas quase retangulares e densas.
- Sem sombra estrutural: a única sombra é a do tooltip de ajuda.
- Texto da interface em português do Brasil, com cada estado explicado na própria tela.

## Colors
Paleta de cinzas frios com um azul de ação e três cores de estado; o valor citado é o do tema escuro, e o claro vem em seguida.

### Primary
- **Azul de ação** (`accent` #4c6fe0; claro #3655c4): único acento da interface. Usado no botão primário, no botão Iniciar bot (`.runner-toggle--start`), em botões de execução das Ferramentas e no foco do teclado (`:focus-visible`, 2px). Hover em `accent-hover` #4264cf (claro #2c47a8).
- **Texto sobre ação** (`on-accent` #ffffff): rótulo de botão azul.

### Secondary (optional)
- **Verde de estado** (`signal-positive` #4cc38a; claro #0f7a4d): saúde, proteção ativa, lucro, status "Rodando" e barra de progresso de Ferramentas.
- **Vermelho de estado** (`signal-negative` #f2767a; claro #c4313a): bot parado por erro, posição sem proteção, perda, botão Parar bot (texto sobre fundo transparente) e botão de perigo.
- **Âmbar de estado** (`signal-warning` #e2a84a; claro #8a5a00): limite atingido, bot parado sem erro, reinicialização pendente.

### Tertiary (optional)
- **Azul-claro de dado** (`signal-neutral` #7c99f0; claro #3655c4): linha do gráfico de preço. É a única cor de série de dado.

### Neutral
- **Canvas** (`canvas` #111214; claro #f6f6f7): fundo da página.
- **Painel** (`panel` #17181b; claro #ffffff): sidebar, painéis, faixa de segurança e métricas.
- **Painel elevado** (`panel-raised` #222429; claro #ececef): modal, item de navegação ativo, botão secundário, tooltip, hover.
- **Entrada** (`input-bg` #131416; claro #ffffff): campos de formulário e blocos de código.
- **Hairline** (`hairline` #2a2c31; claro #e1e2e6) e **hairline forte** (`hairline-strong` #3b3e45; claro #c6c8cf): divisórias e bordas de controle.
- **Texto** (`text-primary` #e8e9ec; `text-secondary` #a9adb6; `text-tertiary` #8d919b; claro #1b1c1f, #4c4f57, #646873): primário para valores, secundário para explicações, terciário para rótulos e metadados.
- **Texto sobre perigo** (`on-negative` #240a0b; claro #ffffff).

### Named Rules
**The One Action Blue Rule.** O azul aparece uma vez por vista como ação principal. Se duas ações competem, a segunda vira secundária (fundo `panel-raised`), não outro azul.

**The Color Means State Rule.** Verde, vermelho e âmbar só aparecem quando comunicam um estado do bot, de uma posição ou de um limite. Rótulos, bordas e títulos de seção ficam em cinza.

## Typography
**Body / Label / Display (mesma família):** `system-ui` com fallbacks `-apple-system`, "Segoe UI Variable Text", "Segoe UI", Roboto e sans-serif. Não há fonte de display separada: `--font-display` e `--font-mono` apontam para a mesma pilha, e a variável `--font-code` (ui-monospace, Cascadia Mono, Consolas) é usada apenas em `<code>`. Números usam `font-variant-numeric: tabular-nums` globalmente, o que substitui uma fonte monoespaçada nas leituras. O caráter é utilitário e neutro, feito para leitura prolongada.

### Hierarchy
- **Headline** (22px, 650, 1.2): título da faixa de segurança; é o único texto grande da tela.
- **Metric / Title de página** (18px, 600): valores de métrica (`.stat-card__value`) e título da página (`.dashboard__title`).
- **Title** (13px, 600): título de painel (`.panel__title`) e rótulo de seção de configuração.
- **Body** (13px, 400, 1.5): texto corrido, explicações de campo (`.param-field__help`, 12.5px, 1.5), mensagens.
- **Label** (12px, 500, tertiary): cabeçalhos de tabela, rótulos de métrica, metadados. Rótulos de campo sobem para 600 em `secondary`.

## Layout
Layout de console de duas colunas: sidebar fixa de 220px à esquerda e área principal (`1fr`) com padding de 28px 32px 48px. Abaixo de 860px a sidebar vira uma faixa superior com navegação em linha que rola horizontalmente, e a área principal usa padding de 20px 16px 120px.

Monitor (Dashboard) usa grade de 3 colunas com gap de 12px e itens `span 2` ou `span 3`; alinhamento pelo topo. Abaixo de 1100px vira coluna única. A ordem vertical é fixa: faixa de segurança, métricas em faixa, avisos de limite, painéis.

Configurações e Ferramentas usam coluna de leitura de até 1040px. Em Configurações, uma linha por configuração: rótulo e explicação à esquerda (`minmax(0, 1fr)`), controle à direita com 200px, separadas por hairline e padding vertical de 14px; índice lateral de 184px com posição sticky. Ferramentas usa `minmax(0, 1fr) 320px` com gap 16px 32px. Abaixo de 860px tudo empilha.

Ritmo de espaçamento observado: valores de 4, 6, 8, 10, 12, 14, 16, 18, 20, 24, 28 e 32px, com 12px e 16px como padrão de gap e padding de painel (cabeçalho 10px 16px, corpo 12px 16px 16px). Não há escala de espaçamento tokenizada.

Breakpoints em uso: 860px (sidebar e formulários empilham), 900px (grade de configurações) e 1100px (grade do monitor).

## Elevation & Depth
Plano, por camadas tonais. A hierarquia é canvas, depois painel, depois painel elevado, e cada nível se separa por hairline de 1px. Nenhum cartão tem sombra.

**Shadow Vocabulary:**
- `0 6px 20px rgb(0 0 0 / 0.18)`: tooltip de ajuda (`.param-hint`), o único elemento com sombra.
- `rgba(0,0,0,0.6)`: scrim do modal (`.modal::backdrop`).

**The Hairline Not Shadow Rule.** Se um elemento precisa se separar do fundo, use uma borda de 1px `hairline` ou um degrau tonal, não sombra. Sombra só cabe em elemento flutuante sobre conteúdo.

## Shapes
Raio único de 6px (`--radius`) em painéis, botões, campos, badges, itens de navegação, tooltips, modal e grades de métrica. Exceções: pontos de status e ícones de ajuda circulares (50%), e botões segmentados de Ferramentas que unem as bordas internas com raio 0.

Bordas são sempre de 1px. Tabelas usam divisória horizontal `hairline` entre linhas, sem bordas verticais. Ícones são SVG de traço (stroke 2, viewBox 24, `currentColor`) em 11 a 14px, nunca emoji nem glifos de fonte. Métricas formam um bloco único com fundo `panel` e borda externa de 1px, sem cartões separados.

## Components
**Botões.** Altura mínima de 44px, padding 9px 18px, 13px com peso 600, raio 6px. Primário: fundo `accent`, texto `on-accent`, hover em `accent-hover`. Secundário (padrão): fundo `panel-raised`, borda `hairline-strong`, texto primário. Perigo: fundo `signal-negative`, texto `on-negative`. Fantasma: fundo transparente. Desabilitado: opacidade 0.4 e cursor `not-allowed`. Não há estado `:active` definido. Iniciar bot é o botão primário de 44px com largura total na sidebar; Parar bot é fantasma com texto vermelho e, no hover, fundo `signal-negative-dim`.

**Badges.** Etiqueta de raio 6px, 11px, peso 500, padding 3px 8px, fundo com a cor de estado em baixa opacidade (`*-dim`) e texto na cor do estado. Tom neutro usa `panel-raised` com texto secundário. Badge "Real" usa tom negativo ao lado do modo.

**Painéis e métricas.** Painel com fundo `panel`, borda `hairline`, raio 6px; cabeçalho com título de 13px e borda inferior; corpo com padding 12px 16px 16px. Métricas não são cartões: são células de uma faixa única dentro de um painel, com rótulo de 12px tertiary acima e valor de 18px abaixo, separadas só pelo espaçamento.

**Faixa de segurança.** Bloco de `role="status"` no topo do monitor, com fundo `panel` e borda `hairline` em estado neutro ou positivo. Estados de alerta (aviso e negativo) trocam o fundo por `*-dim` e a borda pela cor de estado, e o título assume essa cor. Seis leituras em linha à direita, cada uma com rótulo de 12px e valor de 13px com peso 600.

**Limites.** Limite saudável é uma linha discreta sem caixa, com ponto de 8px. Limite atingido ganha fundo `signal-*-dim`, borda do estado e texto primário.

**Entradas.** Fundo `input-bg`, borda `hairline`, raio 6px, padding 9px 12px, 13px. Placeholder em tertiary. Erro troca a borda para `signal-negative` e mostra mensagem de 11px na mesma cor. Campos de seleção trocam a seta nativa por uma seta SVG cinza embutida, com padding direito de 2rem.

**Navegação.** Itens de 13px com peso 500 e padding 10px 12px. Hover e item ativo usam fundo `panel-raised` e texto primário; o ativo tem peso 600. Não há indicador de cor de ação.

**Tabelas.** Cabeçalho de 12px tertiary com peso 500, linhas com padding 9px 10px e divisória `hairline`, sem quebra de linha (`nowrap`). Na tabela de Ferramentas, abaixo de 860px, as colunas Lado e Qtd são ocultadas para caber PnL e motivo.

**Modal.** Fundo `panel-raised`, borda `hairline-strong`, raio 6px, padding 24px, largura máxima de 420px, scrim de 60% de preto.

**Ícones.** Conjunto fixo do componente `Icon` (aviso, cadeado, check, play, stop, cruz, ampulheta), em SVG de traço, herdando a cor do texto.

## Do's and Don'ts
### Do:
- **Do** colocar a faixa de segurança antes de qualquer número e usar o título "Tudo seguro" ou o problema mais urgente como frase principal.
- **Do** manter um único botão de ação azul por vista; ações secundárias usam fundo `panel-raised` e borda `hairline-strong`.
- **Do** usar `signal-positive`, `signal-negative` e `signal-warning` somente quando a cor carrega um estado do bot, posição ou limite.
- **Do** mostrar o contexto de cada número (limite, de quanto para quanto, modo) e explicar estados vazios com o que vai aparecer ali.
- **Do** deixar limites saudáveis sem caixa, com ponto de 8px, e reservar a caixa com fundo `*-dim` para limite atingido.
- **Do** usar raio de 6px e bordas de 1px `hairline` para separar elementos.
- **Do** manter o foco de teclado visível com contorno de 2px `accent` e offset de 2px.

### Don't:
- **Don't** adicionar tom novo fora de `accent`, dos três sinais e da escala de cinzas.
- **Don't** colocar sombra em painéis, cartões ou botões; sombra fica reservada a tooltip e modal.
- **Don't** usar emoji ou glifo de fonte como ícone; use o conjunto SVG do componente `Icon`.
- **Don't** abrir a tela com uma fileira de cartões de métrica antes da faixa de segurança.
- **Don't** usar verde ou vermelho para decorar título ou rótulo de seção.
- **Don't** criar uma fonte de display separada; o caráter da interface vem da densidade e do tabular, não de uma família nova.
- **Don't** mostrar número sem rótulo nem explicação, ou deixar área vazia sem dizer o que vai aparecer ali.
