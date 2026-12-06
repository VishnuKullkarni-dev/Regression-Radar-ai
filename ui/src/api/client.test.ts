import { beforeEach, describe, expect, it, vi } from "vitest";

const { get, post } = vi.hoisted(() => ({ get: vi.fn(), post: vi.fn() }));
vi.mock("axios", () => ({ default: { create: () => ({ get, post }) } }));

import { checkHealth, runAnalysisMarkdown } from "./client";

describe("API client authentication", () => {
  beforeEach(() => {
    get.mockReset().mockResolvedValue({ data: { status: "ready", version: "test" } });
    post.mockReset().mockResolvedValue({ data: { markdown: "# report" } });
  });

  it("checks application readiness rather than process liveness", async () => {
    await checkHealth();

    expect(get).toHaveBeenCalledWith("/ready");
  });

  it("sends the bearer token with Markdown report requests", async () => {
    const request = { repo_path: "C:\\repos\\demo", base_ref: "main", head_ref: "feature" };

    await runAnalysisMarkdown(request, "local-token");

    expect(post).toHaveBeenCalledWith("/api/v1/analyze/markdown", request, {
      headers: { Authorization: "Bearer local-token" },
    });
  });
});
