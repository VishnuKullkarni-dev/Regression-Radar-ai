import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { runAnalysis, runAnalysisMarkdown } from "../api/client";
import { useAnalysisStore } from "../store/analysisStore";
import type { AnalysisResult } from "../types/api";
import { AnalyzePR } from "./AnalyzePR";

vi.mock("../api/client", () => ({
  runAnalysis: vi.fn(),
  runAnalysisMarkdown: vi.fn(),
}));

const result: AnalysisResult = {
  overall_score: 72,
  risk_category: "high",
  data_quality: "high",
  base_ref: "main",
  head_ref: "feature",
  total_files_changed: 2,
  additions: 12,
  deletions: 3,
  signals: {
    historical_hotspot: {
      name: "historical_hotspot",
      score: 72,
      explanation: "Changed file has prior bug fixes.",
      data_quality: "high",
      is_available: true,
      evidence: {},
      recommendations: ["Review the payment flow."],
    },
  },
  weights: { historical_hotspot: 1 },
  why_flagged: ["payments.py has prior bug fixes."],
  recommended_actions: {
    tests_to_run: ["tests/test_payments.py"],
    suggested_reviewers: ["@reviewer"],
    summary: "Review payment changes carefully.",
  },
};

function fill(id: string, value: string) {
  fireEvent.change(document.getElementById(id)!, { target: { value } });
}

function submit() {
  fireEvent.click(screen.getByRole("button", { name: /run analysis/i }));
}

describe("AnalyzePR user journey", () => {
  afterEach(() => cleanup());

  beforeEach(() => {
    useAnalysisStore.setState({ records: [] });
    vi.mocked(runAnalysis).mockReset();
    vi.mocked(runAnalysisMarkdown).mockReset();
  });

  it("shows empty, loading, and evidence-rich success states and records history", async () => {
    let finish!: (value: AnalysisResult) => void;
    vi.mocked(runAnalysis).mockReturnValue(new Promise((resolve) => { finish = resolve; }));
    render(<AnalyzePR />);

    expect(screen.getByText(/fill in the repository path/i)).toBeInTheDocument();
    expect(screen.getByLabelText("Local Git Repository Path")).toHaveAttribute("aria-describedby", "repo_path_help");
    fill("repo_path", "C:\\repos\\payments");
    fill("api_token", "local-test-token");
    fill("base_ref", "main");
    fill("head_ref", "feature");
    submit();

    expect(await screen.findByRole("status")).toHaveAttribute("aria-busy", "true");
    expect(screen.getByText("Analysing repository…")).toBeInTheDocument();
    finish(result);

    expect(await screen.findByText("payments.py has prior bug fixes.")).toBeInTheDocument();
    expect(screen.getByRole("img", { name: "Risk score 72 out of 100, high risk" })).toBeInTheDocument();
    expect(screen.getByText("tests/test_payments.py")).toBeInTheDocument();
    expect(useAnalysisStore.getState().records).toHaveLength(1);
    expect(runAnalysis).toHaveBeenCalledWith(expect.objectContaining({ repo_path: "C:\\repos\\payments" }), "local-test-token");
  });

  it("rejects GitHub URLs in the local manual flow before calling the API", () => {
    render(<AnalyzePR />);
    fill("repo_path", "https://github.com/org/repo/pull/12");
    expect(screen.getByRole("alert")).toHaveTextContent(/GitHub URL analysis is not supported here yet/i);
    expect(screen.getByLabelText("Local Git Repository Path")).toHaveAttribute("aria-invalid", "true");
    expect(screen.getByRole("button", { name: /run analysis/i })).toBeDisabled();
    expect(runAnalysis).not.toHaveBeenCalled();
  });

  it("shows API errors and permits retry without losing the form", async () => {
    vi.mocked(runAnalysis)
      .mockRejectedValueOnce({ response: { data: { detail: "A valid bearer token is required." } } })
      .mockResolvedValueOnce(result);
    render(<AnalyzePR />);
    fill("repo_path", "C:\\repos\\payments");
    fill("api_token", "token");
    submit();

    expect(await screen.findByRole("alert")).toHaveTextContent("A valid bearer token is required.");
    submit();
    expect(await screen.findByText("payments.py has prior bug fixes.")).toBeInTheDocument();
    await waitFor(() => expect(useAnalysisStore.getState().records).toHaveLength(1));
  });

  it("downloads a Markdown report through the bearer-authenticated API", async () => {
    vi.mocked(runAnalysis).mockResolvedValue(result);
    vi.mocked(runAnalysisMarkdown).mockResolvedValue({
      markdown: "# Regression Risk: High",
      overall_score: "72.0",
      category: "high",
    });
    vi.stubGlobal("URL", { ...URL, createObjectURL: vi.fn(() => "blob:test"), revokeObjectURL: vi.fn() });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    render(<AnalyzePR />);
    fill("repo_path", "C:\\repos\\payments");
    fill("api_token", "secret-test-token");
    submit();
    await screen.findByText("payments.py has prior bug fixes.");

    fireEvent.click(screen.getByRole("button", { name: /download markdown report/i }));
    await waitFor(() => expect(runAnalysisMarkdown).toHaveBeenCalledWith(
      expect.objectContaining({ repo_path: "C:\\repos\\payments" }),
      "secret-test-token",
    ));
    expect(click).toHaveBeenCalled();
  });
});
