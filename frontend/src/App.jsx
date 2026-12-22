import { useState, useEffect } from "react";
import { usePolling } from "./hooks/usePolling";
import { api, ApiError } from "./api/client";
import { Dashboard } from "./pages/Dashboard";
import { Operation } from "./pages/Operation";
import { Settings } from "./pages/Settings";
import { Tools } from "./pages/Tools";
import { formatUsd } from "./lib/format";
import { unsaved } from "./lib/unsaved";
import { Modal } from "./components/Modal";
import { Icon } from "./components/Icon";
import "./App.css";
import "./components.css";

const NAV_ITEMS = [
  { id: "dashboard", label: "Monitor" },
  { id: "operation", label: "Operação" },
  { id: "tools", label: "Ferramentas" },
  { id: "settings", label: "Configurações" },
];

const MODE_LABELS = {
  paper: "PAPER",
  live_testnet: "LIVE TESTNET",
  live_mainnet: "LIVE MAINNET",
};

function getModeKey(health) {
  if (!health) return null;
  if (health.mode !== "live") return "paper";
  return health.testnet ? "live_testnet" : "live_mainnet";
}

export default function App() {
  const [activePage, setActivePage] = useState("dashboard");
  const { data: health, error: healthError, refresh: refreshHealth } = usePolling(api.getHealth, 5000);
  const { data: runnerStatus, refresh: refreshRunner } = usePolling(api.getRunnerStatus, 3000);

  const [ping, setPing] = useState(null);
  const [isTogglingRunner, setIsTogglingRunner] = useState(false);
  const [runnerError, setRunnerError] = useState(null);
  const [jobStatus, setJobStatus] = useState(null);
  const [confirmRunner, setConfirmRunner] = useState(null); // "start" | "stop"
  const [pendingPage, setPendingPage] = useState(null);
  const { data: startupCheck, refresh: refreshStartupCheck } = usePolling(api.getRunnerStartCheck, 30000);

  useEffect(() => {
    async function pollJob() {
      try { setJobStatus((await api.getJobStatus()).status); } catch {}
    }
    pollJob();
    const i = setInterval(pollJob, 5000);
    return () => clearInterval(i);
  }, []);

  useEffect(() => {
    function handleSettingsUpdated() {
      refreshStartupCheck();
      refreshHealth();
    }

    window.addEventListener("crypto-bot-settings-updated", handleSettingsUpdated);
    return () => window.removeEventListener("crypto-bot-settings-updated", handleSettingsUpdated);
  }, [refreshStartupCheck, refreshHealth]);

  useEffect(() => {
    function warnUnsaved(e) {
      if (unsaved.current) e.preventDefault();
    }
    window.addEventListener("beforeunload", warnUnsaved);
    return () => window.removeEventListener("beforeunload", warnUnsaved);
  }, []);

  const jobRunning = jobStatus === "running";

  // Mede ping a cada 10s
  useEffect(() => {
    async function measure() {
      try {
        const ms = await api.getPing();
        setPing(ms);
      } catch {
        setPing(null);
      }
    }
    measure();
    const interval = setInterval(measure, 10000);
    return () => clearInterval(interval);
  }, []);

  const isConnected = health != null && !healthError;
  const isRunning = runnerStatus?.running ?? false;
  const mode = health?.mode ?? null;
  const modeKey = getModeKey(health);

  const modeColor = modeKey === "live_mainnet"
    ? "var(--signal-negative)"
    : modeKey === "live_testnet"
    ? "var(--signal-positive)"
    : "var(--text-tertiary)";

  function navigate(page) {
    if (page === activePage) return;
    if (unsaved.current) setPendingPage(page);
    else setActivePage(page);
  }

  function handleRunnerClick() {
    if (isRunning) setConfirmRunner("stop");
    else if (modeKey === "live_mainnet" || startupCheck?.allowed === false) setConfirmRunner("start");
    else handleToggleRunner("start");
  }

  // a ação vem de quem confirmou, não do estado atual do bot
  async function handleToggleRunner(action) {
    setConfirmRunner(null);
    setIsTogglingRunner(true);
    setRunnerError(null);
    try {
      if (action === "stop") {
        await api.stopRunner();
      } else {
        if (jobRunning) {
          setRunnerError("Aguarde o optimizer/backtest terminar antes de iniciar o bot.");
          return;
        }
        await api.startRunner();
      }
      setTimeout(() => refreshRunner(), 1500);
      refreshStartupCheck();
    } catch (err) {
      setRunnerError(err instanceof ApiError ? err.message : "Falha ao alterar estado do bot.");
    } finally {
      setIsTogglingRunner(false);
    }
  }

  const pingColor = ping == null
    ? "var(--text-tertiary)"
    : ping < 100 ? "var(--signal-positive)"
    : ping < 300 ? "var(--signal-warning)"
    : "var(--signal-negative)";



  return (
    <div className="shell">
      <aside className="shell__sidebar">
        <div className="brand">
          <span className="brand__mark">CB</span>
          <div className="brand__text">
            <span className="brand__name">CRYPTO.BOT</span>
            <span className="brand__sub">terminal</span>
          </div>
        </div>

        <nav className="nav">
          {NAV_ITEMS.map((item) => (
            <button
              key={item.id}
              className={`nav__item ${activePage === item.id ? "nav__item--active" : ""}`}
              aria-current={activePage === item.id ? "page" : undefined}
              onClick={() => navigate(item.id)}
            >
              {item.label}
            </button>
          ))}
        </nav>

        <div className="shell__bottom">
          {/* Play/Stop */}
          <button
            className={`runner-toggle ${isRunning ? "runner-toggle--stop" : "runner-toggle--start"}`}
            onClick={handleRunnerClick}
            disabled={isTogglingRunner || !isConnected || (!isRunning && jobRunning)}
            title={
              jobRunning && !isRunning
                ? "Aguarde o optimizer/backtest terminar"
                : isRunning ? "Parar o bot" : "Iniciar o bot"
            }
          >
            {isTogglingRunner
              ? "Aguardando…"
              : isRunning
              ? <><Icon name="stop" size={12} /> Parar bot</>
              : <><Icon name="play" size={12} /> Iniciar bot</>}
          </button>

          {runnerError && (
            <div className="runner-error" role="alert">{runnerError}</div>
          )}

          {!isRunning && startupCheck && (
            <div className={`runner-startup-check ${startupCheck.allowed ? "runner-startup-check--ok" : "runner-startup-check--warn"}`}>
              <div className="runner-startup-check__row">
                <span className="runner-startup-check__label">Saldo mínimo estimado</span>
                <span className="runner-startup-check__value">
                  {formatUsd(startupCheck.required_balance_single_trade)}
                </span>
              </div>
              <div className="runner-startup-check__row">
                <span className="runner-startup-check__label">Saldo atual</span>
                <span className="runner-startup-check__value">
                  {formatUsd(startupCheck.current_balance)}
                </span>
              </div>
              {startupCheck.reason && (
                <div className="runner-startup-check__reason">{startupCheck.reason}</div>
              )}
            </div>
          )}

          {/* Status badge */}
          <div className="shell__status" role="status">
            <span className={`status-dot ${isConnected ? "status-dot--ok" : "status-dot--off"}`} />
            <div className="shell__status-text">
              <span className="shell__status-label">
                {isConnected ? "API conectada" : "API offline"}
              </span>
              <div className="shell__status-meta">
                {mode && (
                  <span
                    className={`shell__mode ${modeKey === "live_mainnet" ? "shell__mode--danger" : ""}`}
                    style={{ color: modeColor }}
                  >
                    {MODE_LABELS[modeKey] ?? mode?.toUpperCase()}
                  </span>
                )}
                {ping != null && (
                  <span className="shell__ping" style={{ color: pingColor }}>
                    {ping}ms
                  </span>
                )}
              </div>
            </div>
          </div>
        </div>
      </aside>

      <main className="shell__main">
        {activePage === "dashboard" && <Dashboard />}
        {activePage === "operation" && <Operation />}
        {activePage === "tools" && <Tools />}
        {activePage === "settings" && <Settings />}
      </main>

      {confirmRunner === "stop" && (
        <Modal
          title="Parar o bot?"
          onCancel={() => setConfirmRunner(null)}
          actions={<>
            <button type="button" className="button button--ghost" onClick={() => setConfirmRunner(null)}>Cancelar</button>
            <button type="button" className="button button--danger" onClick={() => handleToggleRunner("stop")}>Parar bot</button>
          </>}
        >
          <p className="modal__body">
            Parado, o bot não gerencia posições abertas (trailing stop, breakeven e saídas simuladas).
            Em modo Live, ordens de proteção já enviadas à Binance continuam lá.
          </p>
        </Modal>
      )}

      {confirmRunner === "start" && (
        <Modal
          title={modeKey === "live_mainnet" ? "Iniciar em Live Mainnet?" : "Iniciar mesmo assim?"}
          onCancel={() => setConfirmRunner(null)}
          actions={<>
            <button type="button" className="button button--ghost" onClick={() => setConfirmRunner(null)}>Cancelar</button>
            <button type="button" className={`button ${modeKey === "live_mainnet" ? "button--danger" : "button--primary"}`} onClick={() => handleToggleRunner("start")}>Iniciar bot</button>
          </>}
        >
          {modeKey === "live_mainnet" && (
            <p className="modal__body"><strong>Ordens reais, com dinheiro real.</strong></p>
          )}
          {startupCheck?.allowed === false && (
            <p className="modal__body">{startupCheck.reason || "O saldo atual está abaixo do mínimo estimado."}</p>
          )}
        </Modal>
      )}

      {pendingPage && (
        <Modal
          title="Descartar alterações?"
          onCancel={() => setPendingPage(null)}
          actions={<>
            <button type="button" className="button button--ghost" onClick={() => setPendingPage(null)}>Continuar editando</button>
            <button
              type="button"
              className="button button--danger"
              onClick={() => {
                unsaved.current = false;
                setActivePage(pendingPage);
                setPendingPage(null);
              }}
            >
              Descartar
            </button>
          </>}
        >
          <p className="modal__body">Há alterações que ainda não foram salvas.</p>
        </Modal>
      )}
    </div>
  );
}
