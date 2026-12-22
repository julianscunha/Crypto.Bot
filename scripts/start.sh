#!/usr/bin/env bash
# ============================================================
# CRYPTO.BOT STARTUP
# ============================================================

set -uo pipefail

# ============================================================
# ROOT
# ============================================================

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

cd "$ROOT"

# ============================================================
# START
# ============================================================
#
# Delegates to the same interactive launcher used by start.ps1
# (scripts/bootstrap/launcher.py), which validates the environment,
# installs dependencies from scripts/bootstrap/requirements.txt, and
# shows the runtime menu (Runner / Optimizer / Backtest / Frontend /
# Full Stack). Keeping both platform scripts as thin wrappers around
# the same launcher avoids the two diverging out of sync.

# o launcher precisa desses pacotes para abrir; numa instalação nova, instala antes
python3 -c "import colorama, dotenv" 2>/dev/null || python3 -m pip install -r scripts/bootstrap/requirements.txt

python3 -m scripts.bootstrap.launcher
