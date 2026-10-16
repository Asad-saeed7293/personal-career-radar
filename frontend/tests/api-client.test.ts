import { afterEach, describe, expect, it, vi } from "vitest";

import { ApiError, apiGet } from "@/lib/api-client";

describe("apiGet", () => {
  afterEach(() => {
    vi.unstubAllGlobals();
  });

  it("parses the backend error shape into an ApiError", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: false,
      status: 404,
      json: async () => ({ error: { code: "not_found", message: "Discovery not found" } }),
    });
    vi.stubGlobal("fetch", mockFetch);

    await expect(apiGet("/discoveries/999")).rejects.toMatchObject({
      status: 404,
      code: "not_found",
      message: "Discovery not found",
    });
    expect(ApiError).toBeDefined();
  });

  it("returns parsed JSON on success", async () => {
    const mockFetch = vi.fn().mockResolvedValue({
      ok: true,
      status: 200,
      json: async () => ({ hello: "world" }),
    });
    vi.stubGlobal("fetch", mockFetch);

    const result = await apiGet<{ hello: string }>("/health");
    expect(result).toEqual({ hello: "world" });
  });
});
