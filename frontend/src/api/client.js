const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL || "http://127.0.0.1:8000";

class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request(path, options = {}) {
  let response;

  try {
    response = await fetch(`${API_BASE_URL}${path}`, {
      headers: {
        "Content-Type": "application/json",
        ...options.headers,
      },
      ...options,
    });
  } catch {
    throw new ApiError(
      "Não foi possível conectar à API. Ela está rodando?",
      0,
    );
  }

  if (!response.ok) {
    let detail = `Falha na requisição (${response.status})`;

    try {
      const body = await response.json();
      detail = body.detail || detail;
    } catch {
      // response had no JSON body; keep the generic message
    }

    throw new ApiError(detail, response.status);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

export const api = {
  getDashboard: () => request("/dashboard"),
  getRuntime: () => request("/runtime"),
  getPortfolio: () => request("/portfolio"),
  getMetrics: () => request("/metrics"),
  getAdvancedMetrics: () => request("/metrics/advanced"),
  getRiskStatus: () => request("/risk-status"),
  getOpenTrades: () => request("/trades/open"),
  getClosedTrades: () => request("/trades/closed"),
  getHealth: () => request("/health"),
  getSettings: () => request("/settings"),
  getJobStatus: () => request("/jobs/status"),
  updateSettings: (payload) =>
    request("/settings", {
      method: "PUT",
      body: JSON.stringify(payload),
    }),
  getRunnerStatus: () => request("/runner/status"),
  getKlines: (symbol) => request(`/market/klines?symbol=${encodeURIComponent(symbol)}`),
  getRunnerStartCheck: () => request("/runner/start-check"),
  stopRunner: () => request("/runner/stop", { method: "POST" }),
  startRunner: () => request("/runner/start", { method: "POST" }),
  getLiveBalance: () => request("/account/live-balance"),
  getJobProgress: () => request("/jobs/progress"),
  getJobHistory: (page = 1, jobType = "all") => {
    const query = new URLSearchParams({ page: String(page) });
    if (jobType && jobType !== "all") {
      query.set("jtype", jobType);
    }
    return request(`/jobs/history?${query.toString()}`);
  },
  getJobEstimate: (job_type, days) => {
    const query = new URLSearchParams({ jtype: job_type });
    if (days != null) {
      query.set("days", String(days));
    }
    return request(`/jobs/estimate?${query.toString()}`);
  },
  previewApply: () => request("/jobs/preview-apply"),
  resetJob: () => request("/jobs/reset", { method: "POST" }),
  runOptimizer: (days = 90) => request(`/jobs/optimizer?days=${days}`, { method: "POST" }),
  runBacktest: () => request("/jobs/backtest", { method: "POST" }),
  applyBestConfig: () => request("/jobs/apply", { method: "POST" }),

  // Mede o round-trip real em ms comparando timestamp local com o do servidor
  async getPing() {
    const sent = Date.now();
    await request("/health");
    const received = Date.now();
    return received - sent;
  },
};

export { ApiError, API_BASE_URL };
