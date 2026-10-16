import { fireEvent, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import DiscoveriesPage from "@/app/discoveries/page";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

const SAMPLE_DISCOVERY = {
  id: 1,
  source_id: 1,
  external_id: null,
  title: "Cool Repo",
  url: "https://example.com/repo",
  category: "github_repo",
  published_at: null,
  first_seen_at: "2026-01-01T00:00:00Z",
  last_seen_at: "2026-01-01T00:00:00Z",
  summary: "A repo",
  relevance_score: 80,
  score_breakdown: {},
  implementation_potential: "high",
};

describe("DiscoveriesPage", () => {
  it("shows an empty state when there are no discoveries", async () => {
    server.use(
      http.get("http://localhost:8000/api/discoveries", () =>
        HttpResponse.json({ items: [], total: 0, page: 1, page_size: 20 }),
      ),
    );

    renderWithProviders(<DiscoveriesPage />);

    expect(await screen.findByText(/no discoveries yet/i)).toBeInTheDocument();
  });

  it("filters by category", async () => {
    let lastUrl: URL | null = null;
    server.use(
      http.get("http://localhost:8000/api/discoveries", ({ request }) => {
        lastUrl = new URL(request.url);
        return HttpResponse.json({ items: [SAMPLE_DISCOVERY], total: 1, page: 1, page_size: 20 });
      }),
    );

    renderWithProviders(<DiscoveriesPage />);
    await screen.findByText("Cool Repo");

    fireEvent.change(screen.getByLabelText(/category/i), { target: { value: "github_repo" } });

    await waitFor(() => {
      expect(lastUrl?.searchParams.get("category")).toBe("github_repo");
    });
  });

  it("refresh button calls the refresh endpoint and refetches", async () => {
    let refreshCalled = false;
    server.use(
      http.get("http://localhost:8000/api/discoveries", () =>
        HttpResponse.json({ items: [], total: 0, page: 1, page_size: 20 }),
      ),
      http.post("http://localhost:8000/api/discoveries/refresh", () => {
        refreshCalled = true;
        return HttpResponse.json({ runs: [], total_new: 0 });
      }),
    );

    renderWithProviders(<DiscoveriesPage />);
    await screen.findByText(/no discoveries yet/i);

    fireEvent.click(screen.getByRole("button", { name: /refresh now/i }));

    await waitFor(() => expect(refreshCalled).toBe(true));
  });
});
