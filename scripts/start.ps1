# ============================================================
# CRYPTO.BOT STARTUP
# ============================================================

$Host.UI.RawUI.WindowTitle = "CRYPTO.BOT"

Clear-Host

# ============================================================
# ROOT
# ============================================================

$ROOT = Split-Path $PSScriptRoot -Parent

Set-Location $ROOT

# ============================================================
# START
# ============================================================

try {

    # o launcher precisa desses pacotes para abrir; numa instalação nova, instala antes
    python -c "import colorama, dotenv" 2>$null
    if ($LASTEXITCODE -ne 0) { python -m pip install -r scripts/bootstrap/requirements.txt }

    python -m scripts.bootstrap.launcher

}
catch {

    Write-Host ""
    Write-Host $_ -ForegroundColor Red
    Write-Host ""

}
