import { render, screen, waitFor } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";

import { Dashboard } from "./Dashboard";
import { safetyState } from "../components/SafetyStrip";
import { api, ApiError } from "../api/client";

vi.mock("../api/client", async () => {
  const actual = await vi.importActual("../api/client");
  return {
    ...actual,
    api: {
      getDashboard: vi.fn(),
      getRiskStatus: vi.fn(),
      getAdvancedMetrics: vi.fn(),
      getRunnerStatus: vi.fn(() => Promise.resolve({ running: true })),
      getHealth: vi.fn(() => Promise.resolve({ mode: "paper", testnet: true })),
      getSettings: vi.fn(() => Promise.resolve({ symbols: "" })),
      getKlines: vi.fn(),
    },
  };
});

const DASHBOARD_FIXTURE = {
  runtime: {
    websocket_connected: true,
    uptime_seconds: 3725,
    active_symbols: ["BTCUSDT", "ETHUSDT"],
    blocked_signal_reasons: {},
    execution_reasons: {},
  },
  metrics: {
    winrate: 55.5,
    winning_trades: 5,
    losing_trades: 4,
    expectancy: 12.34,
    total_trades: 9,
  },
  portfolio: {
    equity: 1234.56,
    balance: 1000,
    total_pnl: 234.56,
    realized_pnl: 200,
    drawdown: 2.5,
    exposure: 300,
    open_positions: 1,
  },
  open_trades: [],
  recent_closed_trades: [],
};

const RISK_STATUS_FIXTURE = {
  trading_halted: false,
  daily_trade_count: 2,
  max_daily_trades: 20,
  daily_pnl: 10,
  daily_loss_percent: 0,
  max_daily_loss_percent: 5,
};

afterEach(() => {
  vi.clearAllMocks();
});

describe("Dashboard", () => {
  it("shows a loading state before the first fetch resolves", () => {
    api.getDashboard.mockReturnValue(new Promise(() => {}));
    api.getRiskStatus.mockReturnValue(new Promise(() => {}));
    api.getAdvancedMetrics.mockReturnValue(new Promise(() => {}));

    render(<Dashboard />);

    expect(screen.getByText(/conectando ao motor/i)).toBeInTheDocument();
  });

  it("renders portfolio data once the dashboard fetch resolves", async () => {
    api.getDashboard.mockResolvedValue(DASHBOARD_FIXTURE);
    api.getRiskStatus.mockResolvedValue(RISK_STATUS_FIXTURE);
    api.getAdvancedMetrics.mockResolvedValue({ sample_size: 0 });

    render(<Dashboard />);

    await waitFor(() =>
      expect(screen.getByRole("heading", { name: "Monitor" })).toBeInTheDocument(),
    );

    expect(screen.getByText(/1\.234,56/)).toBeInTheDocument();
    expect(screen.getByText("Feed de mercado").nextSibling).toHaveTextContent("Ativo");
    expect(
      screen.getByText("Nenhuma posição aberta. O robô está observando o mercado."),
    ).toBeInTheDocument();
  });

  it("shows an error state when the API is unreachable", async () => {
    api.getDashboard.mockRejectedValue(
      new ApiError("Could not reach the API. Is it running?", 0),
    );
    api.getRiskStatus.mockRejectedValue(new ApiError("down", 0));
    api.getAdvancedMetrics.mockRejectedValue(new ApiError("down", 0));

    render(<Dashboard />);

    await waitFor(() =>
      expect(screen.getByText("Não foi possível conectar à API")).toBeInTheDocument(),
    );

    expect(
      screen.getByText("Could not reach the API. Is it running?"),
    ).toBeInTheDocument();
  });

  it("shows the feed-down badge when the websocket is disconnected", async () => {
    api.getDashboard.mockResolvedValue({
      ...DASHBOARD_FIXTURE,
      runtime: {
        ...DASHBOARD_FIXTURE.runtime,
        websocket_connected: false,
      },
    });
    api.getRiskStatus.mockResolvedValue(RISK_STATUS_FIXTURE);
    api.getAdvancedMetrics.mockResolvedValue({ sample_size: 0 });

    render(<Dashboard />);

    await waitFor(() =>
      expect(screen.getByText("Fora do ar")).toBeInTheDocument(),
    );
  });
});

describe("safetyState", () => {
  const ok = { offline: false, halted: false, unprotected: 0, running: true, feed: true };

  it("puts an unprotected position above every other warning", () => {
    expect(safetyState({ ...ok, running: false, unprotected: 1 })[1]).toBe(
      "Atenção: posição sem proteção",
    );
    expect(safetyState(ok)[1]).toBe("Tudo seguro");
    expect(safetyState({ ...ok, known: false })[1]).toBe("Verificando…");
    expect(safetyState({ ...ok, paper: true })[1]).toBe("Simulação em andamento");
  });
});
