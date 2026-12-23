# -*- coding: utf-8 -*-

import asyncio
import json
import time
import subprocess
import sys
import shutil
import os

# Must run before the console_logger import below -- it reads this
# env var at MODULE IMPORT time to pick the log filename. The
# launcher stays alive for the whole session logging its own startup
# checklist, running in parallel with the API process it spawns (also
# writing to the default runtime.log/errors.log) -- see
# core/utils/console_logger.py's "PER-PROCESS LOG FILE" comment for
# why two processes sharing one log file silently corrupts/drops
# lines.
os.environ.setdefault(
    "CRYPTO_BOT_LOG_PROCESS",
    "launcher"
)

from pathlib import Path

from core.utils.console_logger import (
    log
)

from scripts.bootstrap.validate import (
    validate_environment
)

from scripts.bootstrap.bootstrap import (
    install_requirements
)

# os processos filhos não podem herdar a etiqueta e gravar no log do launcher
os.environ.pop("CRYPTO_BOT_LOG_PROCESS", None)

# =====================================================
# ROOT
# =====================================================

ROOT = (
    Path(__file__)
    .resolve()
    .parent
    .parent
    .parent
)

# =====================================================
# STATUS LINE
# =====================================================

def status_line(
    label,
    value
):

    return (
        f"{label:.<30} {value}"
    )

# =====================================================
# SALDO
# =====================================================

def _live_balance_label():

    # em modo live o account_balance do .env não vale: pergunta à exchange
    try:

        from core.services.startup_balance_service import build_startup_balance_report

        report = asyncio.run(build_startup_balance_report())

        if report.get("from_exchange"):

            usd = f"{report['current_balance']:,.2f}".translate(str.maketrans(",.", ".,"))

            return f"US$ {usd} (na exchange)"

    except Exception:

        pass

    return "indisponível (confira as chaves no painel)"

# =====================================================
# MENU
# =====================================================

def _br(value):

    return f"{value}".replace(".", ",")


def show_menu():

    from colorama import Fore, Style

    from core.config import settings_repository

    # sempre do .env: o painel web pode ter mudado com o menu aberto
    current = settings_repository.get_settings()

    mode    = current["mode"].upper()
    testnet = current["binance_testnet"]

    # cor = risco do dinheiro em jogo, mesma convenção dos logs
    if mode != "LIVE":
        color, name, note = Fore.GREEN, "PAPER", "simulado, nenhuma ordem sai do computador"
    elif testnet:
        color, name, note = Fore.YELLOW, "TESTNET", "ordens na Binance com dinheiro fictício"
    else:
        color, name, note = Fore.RED, "MAINNET", "ORDENS COM DINHEIRO REAL"

    if mode == "LIVE":
        balance_label = _live_balance_label()
    else:
        balance_label = f"US$ {_br(current['account_balance'])} (simulado)"

    dim, bold, reset = Style.DIM, Style.BRIGHT, Style.RESET_ALL
    rule = f"  {dim}{'─' * 62}{reset}"

    def fact(label, value):
        print(f"  {dim}{label:<8}{reset}{value}")

    def group(title):
        print(f"\n  {bold}{title}{reset}")

    def option(key, title, detail):
        print(f"    {bold}{key}{reset}  {title:<16}{dim}{detail}{reset}")

    print(f"\n  {bold}Crypto.Bot{reset}")
    print(rule)
    fact("Modo", f"{color}{bold}{name}{reset}  {note}")
    fact("Pares", f"{current['symbols'].replace(',', ', ')} · candles de {current['kline_interval']}")
    fact("Entrada", current["entry_strategy"])
    fact("Saldo", balance_label)
    fact("Risco", (
        f"{_br(current['risk_per_trade_percent'])}% por trade · "
        f"retorno mínimo {_br(current['minimum_risk_reward_ratio'])} · "
        f"até {current['max_open_positions']} posições"
    ))
    print(rule)

    group("Operar")
    option("5", "Painel + API", "recomendado: o bot é iniciado pelo navegador")
    option("1", "Só o bot", "no terminal, sem painel")
    option("4", "Só o painel", "precisa da API rodando")

    group("Testar a estratégia (não envia ordens)")
    option("2", "Otimizador", "calibra TP/SL; pode levar horas")
    option("3", "Backtest", "roda o histórico; alguns minutos")

    group("Configurar")
    option("6", "Modo", "Paper, Testnet ou Mainnet (dinheiro real)")
    option("7", "Mercado", "pares, candle e estratégia")

    print()
    option("0", "Sair", "")
    print()


def _ask_history_days():

    try:

        answer = input("  Dias de histórico, 30, 60 ou 90 [90]: ").strip()

    except (EOFError, KeyboardInterrupt):

        answer = ""

    return answer if answer in ("30", "60", "90") else "90"

# =====================================================
# SAFE TERMINATION
# =====================================================

def terminate_process(
    process
):

    if not process:

        return

    try:

        if os.name == "nt":

            subprocess.run(
                [
                    "taskkill",
                    "/F",
                    "/T",
                    "/PID",
                    str(process.pid)
                ],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )

            process.wait(
                timeout=5
            )

        else:

            process.terminate()

            process.wait(
                timeout=5
            )

    except Exception:

        try:

            process.kill()

        except Exception:

            pass

# =====================================================
# RUN PROCESS
# =====================================================

def run_process(
    command,
    cwd=None
):

    process = None

    try:

        process = subprocess.Popen(
            command,
            cwd=cwd
        )

        process.wait()

    except KeyboardInterrupt:

        print()

        log(
            "SYSTEM",
            "Encerrado.",
            "SUCCESS"
        )

        terminate_process(
            process
        )

    except Exception as error:

        terminate_process(
            process
        )

        (ROOT / "logs").mkdir(
            parents=True,

            exist_ok=True
        )

        with open(
            ROOT / "logs" / "errors.log",
            "a",
            encoding="utf-8"
        ) as file:

            file.write(
                f"{str(error)}\n"
            )

        log(
            "SYSTEM",
            status_line(
                "Runtime",
                "FAILED"
            ),
            "ERROR"
        )

# =====================================================
# RUNNER
# =====================================================

def start_runner():

    from core.services.process_guard import balance_block_reason
    from core.services.startup_balance_service import build_startup_balance_report

    reason = balance_block_reason(asyncio.run(build_startup_balance_report()))

    if reason:

        log("SYSTEM", reason, "ERROR")

        return

    run_process(
        [
            sys.executable,
            "-m",
            "apps.trader.runner"
        ]
    )

# =====================================================
# OPTIMIZER
# =====================================================

BEST_CONFIG = ROOT / "core" / "config" / "best_config.json"

ATR_KEYS = (
    "atr_stop_multiplier",
    "atr_take_profit_multiplier",
    "atr_trailing_multiplier"
)


def _offer_best_config(since: float):

    # o .env vence o best_config.json: sem aplicar, o resultado não vale
    if not BEST_CONFIG.exists() or BEST_CONFIG.stat().st_mtime <= since:

        return

    data = json.loads(BEST_CONFIG.read_text(encoding="utf-8"))
    params = data.get("params", data)
    best = {key: params[key] for key in ATR_KEYS if key in params}

    print(f"\n  Melhor configuração: {best}")

    try:

        answer = input("  Aplicar ao .env para o bot usar? [s/N]: ").strip().lower()

    except (EOFError, KeyboardInterrupt):

        answer = ""

    if answer != "s":

        print("  Não aplicada. O bot continua com os valores do .env.")

        return

    from core.config import settings_repository

    settings_repository.update_settings(**best)

    print("  Aplicada.")


def _run_tool(job_type: str, extra_args: list):

    # mesmo registro que o painel web faz, para o histórico ser um só
    from core.config import settings_repository
    from core.services import job_history
    from core.services.job_estimation_service import (
        build_job_profile,
        get_system_profile,
        parse_days_from_extra_args
    )

    os.environ["CRYPTO_BOT_LOG_PROCESS"] = job_type

    module, report_name = {
        "optimizer": ("backtest.optimizer.optimizer_engine", "optimizer_report.json"),
        "backtest": ("backtest.runner", "report.json")
    }[job_type]

    report = ROOT / "backtest" / "reports" / report_name

    current = settings_repository.get_settings()
    workload = build_job_profile(
        job_type=job_type,
        days=parse_days_from_extra_args(extra_args) if job_type == "optimizer" else 90,
        symbols=current["symbols"].split(","),
        interval=current["kline_interval"],
        minimum_rr=current["minimum_risk_reward_ratio"]
    )

    started_at = time.time()

    run_process([sys.executable, "-m", module] + extra_args)

    finished_at = time.time()

    # relatório antigo ou ausente = esta execução não produziu resultado
    result = None

    if report.exists() and report.stat().st_mtime >= started_at:

        result = json.loads(report.read_text(encoding="utf-8"))

    job_history.save_history({
        "type": job_type,
        "status": "done" if result else "error",
        "started_at": started_at,
        "finished_at": finished_at,
        "elapsed_seconds": round(finished_at - started_at),
        "extra_args": extra_args,
        "workload": workload,
        "hardware": get_system_profile(),
        **(
            {"result_summary": job_history.extract_summary(result, job_type)}
            if result else {"error": "sem resultado (veja o terminal)"}
        )
    })


def start_optimizer():

    started_at = time.time()

    _run_tool("optimizer", ["--days", _ask_history_days()])

    _offer_best_config(started_at)

# =====================================================
# BACKTEST
# =====================================================

def start_backtest():

    _run_tool("backtest", [])

# =====================================================
# FRONTEND AVAILABILITY
# =====================================================
#
# There is no frontend/ directory in this project yet -- per
# docs/README_FULL.md's roadmap, "frontend operational dashboard" is
# listed under upcoming modules, not something already built.
# Calling `npm run dev` with cwd=frontend/ before it exists raises
# FileNotFoundError. Guard for it explicitly with a clear message
# instead of letting that crash propagate uncaught.

def frontend_available():

    return (
        ROOT / "frontend"
    ).exists()


def warn_frontend_unavailable():

    log(
        "SYSTEM",
        status_line(
            "Frontend",
            "NOT_FOUND"
        ),
        "WARNING"
    )

    log(
        "SYSTEM",
        (
            "No frontend/ directory found. "
            "The dashboard frontend is on the roadmap "
            "(see docs/README_FULL.md) but not built yet. "
            "Use the API at http://127.0.0.1:8000 "
            "directly, or run option [1] Runner."
        ),
        "WARNING"
    )

# =====================================================
# NPM RESOLUTION
# =====================================================
#
# On Windows, npm is actually npm.cmd (a batch script), and
# subprocess.Popen(["npm", ...]) without shell=True raises
# FileNotFoundError ([WinError 2]) because CreateProcess doesn't
# resolve PATHEXT extensions the way a shell does. shutil.which()
# finds the correct executable (npm.cmd on Windows, npm on
# Linux/macOS) without needing shell=True, which would otherwise
# require careful argument escaping.

def resolve_npm_command():

    npm_path = shutil.which(
        "npm"
    )

    if npm_path is None:

        return None

    return [
        npm_path,
        "run",
        "dev"
    ]


def warn_npm_not_found():

    log(
        "SYSTEM",
        status_line(
            "Frontend",
            "NPM_NOT_FOUND"
        ),
        "WARNING"
    )

    log(
        "SYSTEM",
        (
            "npm was not found on PATH. Install Node.js "
            "(https://nodejs.org) and restart this launcher, or run "
            "the frontend manually: cd frontend && npm run dev"
        ),
        "WARNING"
    )

# =====================================================
# FRONTEND DEPENDENCIES
# =====================================================
#
# node_modules/ is never shipped (it's large and reproducible), so
# a fresh checkout has frontend/ with no node_modules/ yet. Running
# `npm run dev` (which is really just `vite`) before `npm install`
# fails with "'vite' is not recognized..." -- this installs
# dependencies automatically the first time, the same way
# install_requirements() does for the Python side.

def frontend_dependencies_installed(
    npm_command
):

    return (
        ROOT / "frontend" / "node_modules"
    ).exists()


def install_frontend_dependencies(
    npm_path
):

    log(
        "SYSTEM",
        status_line(
            "Frontend deps",
            "INSTALLING"
        ),
        "WARNING"
    )

    result = subprocess.run(
        [
            npm_path,
            "install"
        ],
        cwd=str(
            ROOT / "frontend"
        )
    )

    if result.returncode != 0:

        log(
            "SYSTEM",
            status_line(
                "Frontend deps",
                "INSTALL_FAILED"
            ),
            "ERROR"
        )

        return False

    log(
        "SYSTEM",
        status_line(
            "Frontend deps",
            "INSTALLED"
        ),
        "SUCCESS"
    )

    return True

# =====================================================
# FRONTEND
# =====================================================

def start_frontend():

    if not frontend_available():

        warn_frontend_unavailable()

        return

    npm_command = resolve_npm_command()

    if npm_command is None:

        warn_npm_not_found()

        return

    if not frontend_dependencies_installed(npm_command):

        if not install_frontend_dependencies(npm_command[0]):

            return

    run_process(
        npm_command,
        cwd=str(
            ROOT / "frontend"
        )
    )

# =====================================================
# FULL STACK
# =====================================================
#
# "Full stack" currently means the two backend processes that
# actually exist: the API (apps.api.main, served via uvicorn) and
# the live paper-trading runner (apps.trader.runner). The frontend
# is included automatically once frontend/ exists, but its absence
# must never crash the API + Trader stack that IS available today.

def start_fullstack():

    api_process = None

    runner_process = None

    frontend_process = None

    try:

        api_process = (
            subprocess.Popen(
                [
                    sys.executable,
                    "-m",
                    "uvicorn",
                    "apps.api.main:app",
                    "--host",
                    "127.0.0.1",
                    "--port",
                    "8000",
                    "--log-level",
                    "warning"
                ]
            )
        )

        log(
            "SYSTEM",
            status_line(
                "API",
                "http://127.0.0.1:8000"
            ),
            "SUCCESS"
        )

        log(
            "SYSTEM",
            status_line(
                "Trader",
                "AGUARDANDO — inicie o bot pela interface web (▶)"
            ),
            "WARNING"
        )

        npm_command = (
            resolve_npm_command()
            if frontend_available()
            else None
        )

        frontend_ready = (
            npm_command is not None
            and (
                frontend_dependencies_installed(npm_command)
                or install_frontend_dependencies(npm_command[0])
            )
        )

        if not frontend_ready:

            if npm_command is None and frontend_available():

                warn_npm_not_found()

            elif not frontend_available():

                warn_frontend_unavailable()

            api_process.wait()

        else:

            frontend_process = (
                subprocess.Popen(
                    npm_command,
                    cwd=str(
                        ROOT / "frontend"
                    )
                )
            )

            log(
                "SYSTEM",
                status_line(
                    "Frontend",
                    "RUNNING"
                ),
                "SUCCESS"
            )

            frontend_process.wait()

    except KeyboardInterrupt:

        print()

        log(
            "SYSTEM",
            "Encerrado.",
            "SUCCESS"
        )

    finally:

        terminate_process(
            api_process
        )

        terminate_process(
            runner_process
        )

        terminate_process(
            frontend_process
        )

# =====================================================
# MAIN
# =====================================================

def main():

    # console em cp1252 ou saída redirecionada não pode derrubar o menu
    for stream in (sys.stdout, sys.stderr):

        if hasattr(stream, "reconfigure"):

            stream.reconfigure(errors="replace")

    if not validate_environment():

        return

    if not install_requirements():

        return

    from dotenv import load_dotenv

    from core.config import settings_repository

    while True:

        show_menu()

        try:

            option = input(
                "  Opção: "
            )

        except (KeyboardInterrupt, EOFError):

            print()

            log(
                "SYSTEM",
                "Encerrado.",
                "SUCCESS"
            )

            return

        # o painel web pode ter gravado no .env: os processos filhos
        # herdam este ambiente, então recarrega antes de iniciar algo
        load_dotenv(settings_repository.ENV_PATH, override=True)

        # =================================================
        # CONFIGURAÇÃO (volta ao menu)
        # =================================================

        if option in ("6", "7"):

            from scripts.bootstrap import config_menu

            if option == "6":

                config_menu.configure_mode()

            else:

                config_menu.configure_market()

            continue

        # =================================================
        # RUNNER
        # =================================================

        if option == "1":

            start_runner()

            break

        # =================================================
        # OPTIMIZER
        # =================================================

        elif option == "2":

            start_optimizer()

            break

        # =================================================
        # BACKTEST
        # =================================================

        elif option == "3":

            start_backtest()

            break

        # =================================================
        # FRONTEND
        # =================================================

        elif option == "4":

            start_frontend()

            break

        # =================================================
        # FULL STACK
        # =================================================

        elif option == "5":

            start_fullstack()

            break

        # =================================================
        # EXIT
        # =================================================

        elif option == "0":

            log(
                "SYSTEM",
                "Encerrado.",
                "SUCCESS"
            )

            return

        # =================================================
        # INVALID OPTION
        # =================================================

        else:

            log(
                "SYSTEM",
                "Opção inválida. Digite um número de 0 a 7.",
                "WARNING"
            )

# =====================================================
# ENTRYPOINT
# =====================================================

if __name__ == "__main__":

    main()
