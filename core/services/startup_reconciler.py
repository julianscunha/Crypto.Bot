# -*- coding: utf-8 -*-

"""
Reconciliação de startup — compara o estado real da Binance com
o banco local e corrige divergências antes do bot começar a operar.

Cenários cobertos:

1. Posição OPEN no banco, mas OCO já resolvida na Binance (ALL_DONE)
   → Posição fechou enquanto o bot estava offline. Marca como fechada
   com reason=RECONCILED_CLOSED.

2. Posição OPEN no banco, sem nenhuma ordem aberta na Binance
   (a Binance confirma explicitamente que a OCO não existe — código
   -2013 "Order does not exist")
   → Emergência: tenta colocar market sell imediatamente, depois
   marca como fechada. Qualquer outro erro (rede, auth, timeout) NÃO
   aciona esse fechamento automático — o estado real é desconhecido,
   e agir às cegas é mais arriscado que alertar o operador.

3. Nenhuma posição OPEN no banco, mas há ordens abertas na Binance
   → Posição foi aberta fora do bot ou o banco foi apagado/perdido.
   Loga CRITICAL — não cria registro para não distorcer as métricas,
   mas não fecha/cancela nada automaticamente (estado desconhecido).

Trades sem `order_list_id` (criados antes do rastreamento de ordens
existir) não podem ser verificados contra a Binance — também logam
CRITICAL, já que representam uma posição real potencialmente sem
proteção que a reconciliação não consegue confirmar.

Todo ponto CRITICAL aqui também dispara um alerta externo via webhook
(core/services/alert_service.py, configurado por WEBHOOK_ALERT_URL) —
best-effort, nunca bloqueia nem falha a reconciliação caso o webhook
esteja indisponível ou desconfigurado.
"""

from datetime import timezone

from core.services.alert_service import send_alert
from core.services.binance_trading_client import BinanceTradingError, oco_sold_quantity
from core.utils.console_logger import log
from data.storage.repositories.trades_repository import trades_repository


DEFAULT_USER_ID = 0

# Binance error code for "Order does not exist". -2018 (order list
# unknown to this account: keys/testnet switched or testnet reset)
# deliberately only alerts -- selling there could sell other holdings.
ORDER_NOT_FOUND_CODE = -2013


async def reconcile_on_startup(client, symbols: list[str] | None = None) -> None:

    log("SYSTEM", "RECONCILIAÇÃO iniciando…")

    await _reconcile_pending(client)

    open_trades = trades_repository.get_open_trades(
        user_id=DEFAULT_USER_ID
    )

    if not open_trades:
        log("SYSTEM", "RECONCILIAÇÃO OK — sem posições abertas no banco")

    else:

        log(
            "SYSTEM",
            f"RECONCILIAÇÃO verificando {len(open_trades)} posição(ões) abertas"
        )

        for trade in open_trades:

            await _reconcile_trade(client, trade, open_trades)

    await _reconcile_orphan_orders(client, open_trades, symbols)

    log("SYSTEM", "RECONCILIAÇÃO concluída")


async def _reconcile_trade(client, trade, open_trades) -> None:

    symbol    = trade.symbol
    trade_id  = trade.id

    # =========================================================
    # Sem order_list_id — posição criada antes da implementação
    # do rastreamento. Não conseguimos verificar o estado real.
    # =========================================================

    if not trade.order_list_id:

        message = (
            f"RECONCILIAÇÃO {symbol} id={trade_id}: "
            "sem order_list_id — posição real sem verificação "
            "possível contra a Binance — INTERVENÇÃO MANUAL NECESSÁRIA"
        )

        log("SYSTEM", message, "CRITICAL")

        await send_alert(
            "CRITICAL",
            message,
            symbol=symbol,
            trade_id=trade_id
        )

        return

    # =========================================================
    # Verifica OCO na Binance
    # =========================================================

    try:
        status = await client.get_order_list_status(
            symbol=symbol,
            order_list_id=int(trade.order_list_id)
        )

        list_status = status.get("listOrderStatus", "")

        if list_status == "ALL_DONE":

            # ALL_DONE também é o status de uma OCO cancelada: só a
            # quantidade executada das pernas diz se a posição saiu
            # try próprio: um -2013 de uma perna não significa que a
            # OCO sumiu, e não pode disparar venda
            try:
                sold = await oco_sold_quantity(client, symbol, status)

            except Exception as error:

                message = (
                    f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                    f"falha ao consultar as ordens da OCO ({error}) — "
                    "INTERVENÇÃO MANUAL NECESSÁRIA"
                )

                log("SYSTEM", message, "CRITICAL")

                await send_alert(
                    "CRITICAL", message, symbol=symbol, trade_id=trade_id
                )

                return

            if sold <= 0:

                log(
                    "SYSTEM",
                    (
                        f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                        "OCO cancelada sem executar — posição sem proteção, "
                        "tentando fechar com market sell"
                    ),
                    "ERROR"
                )

                await _emergency_close(client, trade, open_trades)

                return

            # tolerância só para o arredondamento ao step size
            if sold < trade.quantity * 0.999:

                message = (
                    f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                    f"OCO encerrada com execução parcial ({sold} de "
                    f"{trade.quantity}) — INTERVENÇÃO MANUAL NECESSÁRIA"
                )

                log("SYSTEM", message, "CRITICAL")

                await send_alert(
                    "CRITICAL",
                    message,
                    symbol=symbol,
                    trade_id=trade_id
                )

                return

            # OCO executou enquanto bot estava offline
            log(
                "SYSTEM",
                (
                    f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                    "OCO já resolvida — marcando como fechada"
                ),
                "WARNING"
            )

            exit_price, pnl = await real_exit(
                client, trade,
                trade.current_price or trade.entry_price,
                trade.unrealized_pnl or 0.0
            )

            trades_repository.close_trade(
                trade_id=trade_id,
                exit_price=exit_price,
                pnl=pnl,
                reason="RECONCILED_CLOSED"
            )

        elif list_status == "EXECUTING":

            # OCO ainda ativa — posição OK
            log(
                "SYSTEM",
                f"RECONCILIAÇÃO {symbol} id={trade_id}: OCO ativa — OK"
            )

        else:

            # Status desconhecido — logar para inspeção manual
            log(
                "SYSTEM",
                (
                    f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                    f"status desconhecido '{list_status}' — verificação manual"
                ),
                "WARNING"
            )

    except BinanceTradingError as error:

        if error.binance_code == ORDER_NOT_FOUND_CODE:

            # A Binance confirma explicitamente que a OCO não existe
            # mais — só nesse caso é seguro assumir que a posição
            # ficou desprotegida e tentar o fechamento de emergência.

            log(
                "SYSTEM",
                (
                    f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                    f"OCO não encontrada ({error}) — "
                    "tentando fechar posição com market sell"
                ),
                "ERROR"
            )

            await _emergency_close(client, trade, open_trades)

            return

        # Qualquer outro erro (rede, auth, timeout, erro inesperado da
        # Binance) não permite concluir que a OCO sumiu -- o estado
        # real é desconhecido. Fechar automaticamente aqui poderia
        # duplicar/cancelar uma proteção que na verdade ainda existe.

        message = (
            f"RECONCILIAÇÃO {symbol} id={trade_id}: "
            f"falha ao consultar OCO ({error}) — estado real "
            "desconhecido — INTERVENÇÃO MANUAL NECESSÁRIA"
        )

        log("SYSTEM", message, "CRITICAL")

        await send_alert(
            "CRITICAL",
            message,
            symbol=symbol,
            trade_id=trade_id
        )


async def has_untracked_sell(client, symbol, open_trades) -> bool:

    known = {
        int(t.order_list_id) for t in open_trades if t.order_list_id
    }

    return any(
        o.get("side") == "SELL" and o.get("orderListId", -1) not in known
        for o in await client.get_open_orders(symbol=symbol)
    )


async def sold_since_open(client, trade) -> float:
    """
    Quantidade do símbolo vendida na exchange desde a abertura do trade.
    É a única fonte que sobrevive a um restart: vender sem olhar para ela
    pode repetir uma venda e consumir outras moedas da conta.
    """

    # created_at é gravado em UTC sem fuso
    opened_ms = int(trade.created_at.replace(tzinfo=timezone.utc).timestamp() * 1000)

    return sum(
        float(fill.get("qty", 0.0))
        for fill in await client.get_my_trades(trade.symbol, opened_ms)
        if fill.get("isBuyer") is False
    )


async def real_exit(client, trade, price: float, pnl: float) -> tuple[float, float]:
    """
    (preço médio, PnL) das vendas executadas desde a abertura. Sem resposta
    completa da Binance, devolve a estimativa recebida. Comissão paga em
    outra moeda (BNB) não entra na conta.
    """

    try:

        opened_ms = int(trade.created_at.replace(tzinfo=timezone.utc).timestamp() * 1000)

        sells = [
            fill
            for fill in await client.get_my_trades(trade.symbol, opened_ms)
            if fill.get("isBuyer") is False
        ]

        sold = sum(float(fill["qty"]) for fill in sells)

        if sold < trade.quantity * 0.999:

            return price, pnl

        average = sum(float(fill["quoteQty"]) for fill in sells) / sold

        fee = sum(
            float(fill["commission"])
            for fill in sells
            if trade.symbol.endswith(fill["commissionAsset"])
        ) * trade.quantity / sold

        return average, (average - trade.entry_price) * trade.quantity - fee

    except Exception as error:

        log("SYSTEM", f"PNL REAL indisponível {trade.symbol}: {error} -- usando estimativa", "WARNING")

        return price, pnl


async def _emergency_close(client, trade, open_trades) -> None:

    symbol   = trade.symbol
    trade_id = trade.id

    try:
        # uma venda em aberto que o banco não conhece pode ser a OCO
        # substituta desta posição: vender agora duplicaria a saída
        if await has_untracked_sell(client, symbol, open_trades):
            raise RuntimeError("há ordem de venda não rastreada em aberto")

        if await sold_since_open(client, trade) > trade.quantity * 0.001:
            raise RuntimeError("já houve venda deste par desde a abertura do trade")

        await client.place_market_order(
            symbol=symbol,
            side="SELL",
            quantity=trade.quantity
        )

        exit_price, pnl = await real_exit(
            client, trade,
            trade.current_price or trade.entry_price,
            trade.unrealized_pnl or 0.0
        )

        trades_repository.close_trade(
            trade_id=trade_id,
            exit_price=exit_price,
            pnl=pnl,
            reason="RECONCILED_EMERGENCY_CLOSE"
        )

        log(
            "SYSTEM",
            (
                f"RECONCILIAÇÃO {symbol} id={trade_id}: "
                "posição fechada com market sell de emergência"
            ),
            "WARNING"
        )

    except Exception as sell_error:

        message = (
            f"RECONCILIAÇÃO {symbol} id={trade_id}: "
            f"FALHA NO FECHAMENTO DE EMERGÊNCIA — {sell_error} — "
            "INTERVENÇÃO MANUAL NECESSÁRIA IMEDIATAMENTE"
        )

        log("SYSTEM", message, "ERROR")

        await send_alert(
            "CRITICAL", message, symbol=symbol, trade_id=trade_id
        )


async def _reconcile_pending(client) -> None:

    # compra enviada (ou quase) sem registro: o processo morreu no meio
    for pending in trades_repository.get_pending():

        try:

            order = await client.get_order_by_client_id(
                pending.symbol, pending.entry_order_id
            )

        except Exception as error:

            # -2013: a ordem não existe, a compra nunca aconteceu
            if getattr(error, "binance_code", None) == -2013:

                trades_repository.delete_pending(pending.id)

                continue

            order = {"status": f"consulta falhou: {error}"}

        never_filled = (
            order.get("status") in ("EXPIRED", "EXPIRED_IN_MATCH", "CANCELED", "REJECTED")
            and float(order.get("executedQty", 0)) == 0
        )

        recorded = order.get("orderId") is not None and any(
            trade.entry_order_id == str(order["orderId"])
            for trade in trades_repository.get_open_trades(user_id=pending.user_id)
        )

        if never_filled or recorded:

            trades_repository.delete_pending(pending.id)

            continue

        message = (
            f"COMPRA SEM REGISTRO symbol={pending.symbol} "
            f"status={order.get('status')} qty={order.get('executedQty')} -- "
            "confira a posição e o stop na Binance; o par fica bloqueado "
            f"até apagar a linha id={pending.id} (status PENDING) de trades.db"
        )

        log("SYSTEM", message, "CRITICAL")

        await send_alert("CRITICAL", message, symbol=pending.symbol)


async def _reconcile_orphan_orders(client, open_trades, symbols) -> None:

    # =========================================================
    # Ordens/OCOs abertas na Binance que não têm nenhum trade OPEN
    # correspondente no banco local -- posição aberta fora do bot,
    # ou banco local apagado/perdido. Não sabemos o histórico dessa
    # posição, então só alertamos: nunca cancelamos ou fechamos nada
    # aqui.
    # =========================================================

    if symbols is None:

        from core.config.settings import settings
        symbols = settings.SYMBOLS

    known_order_list_ids = {
        int(trade.order_list_id)
        for trade in open_trades
        if trade.order_list_id
    }

    for symbol in symbols:

        try:
            orders = await client.get_open_orders(symbol=symbol)

        except Exception as error:

            log(
                "SYSTEM",
                (
                    f"RECONCILIAÇÃO {symbol}: falha ao consultar ordens "
                    f"abertas na Binance ({error}) — verificação de "
                    "ordens órfãs pulada para este símbolo"
                ),
                "WARNING"
            )
            continue

        seen_order_list_ids = set()

        for order in orders:

            order_list_id = order.get("orderListId", -1)

            # Já reportada (as duas pernas de uma OCO aparecem como
            # entradas separadas em /api/v3/openOrders)
            if order_list_id in seen_order_list_ids:
                continue

            is_orphan = (
                order_list_id == -1
                or order_list_id not in known_order_list_ids
            )

            if not is_orphan:
                continue

            seen_order_list_ids.add(order_list_id)

            message = (
                f"RECONCILIAÇÃO {symbol}: ordem órfã na Binance sem "
                f"trade correspondente no banco local "
                f"(orderId={order.get('orderId')}, "
                f"orderListId={order_list_id}) — posição real "
                "possivelmente sem rastreamento — "
                "INTERVENÇÃO MANUAL NECESSÁRIA"
            )

            log("SYSTEM", message, "CRITICAL")

            await send_alert(
                "CRITICAL",
                message,
                symbol=symbol,
                order_id=order.get("orderId"),
                order_list_id=order_list_id
            )
