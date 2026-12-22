import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";

import App from "./App";
import { api } from "./api/client";

vi.mock("./pages/Dashboard", () => ({ Dashboard: () => null }));
vi.mock("./api/client", async () => ({
  ...(await vi.importActual("./api/client")),
  api: {
    getHealth: vi.fn(),
    getRunnerStatus: vi.fn(),
    getRunnerStartCheck: vi.fn(),
    getJobStatus: vi.fn(),
    getPing: vi.fn(),
    startRunner: vi.fn(),
    stopRunner: vi.fn(),
  },
}));

describe("App runner toggle", () => {
  it("only stops the bot after confirmation", async () => {
    api.getHealth.mockResolvedValue({ mode: "paper" });
    api.getRunnerStatus.mockResolvedValue({ running: true });
    api.getRunnerStartCheck.mockResolvedValue(null);
    api.getJobStatus.mockResolvedValue({ status: "idle" });
    api.getPing.mockResolvedValue(1);
    api.stopRunner.mockResolvedValue({});

    render(<App />);

    const toggle = await screen.findByRole("button", { name: /parar bot/i });
    await waitFor(() => expect(toggle).toBeEnabled());
    fireEvent.click(toggle);
    expect(api.stopRunner).not.toHaveBeenCalled();

    fireEvent.click(screen.getAllByRole("button", { name: /parar bot/i }).at(-1));

    await waitFor(() => expect(api.stopRunner).toHaveBeenCalled());
    expect(api.startRunner).not.toHaveBeenCalled();
  });
});
