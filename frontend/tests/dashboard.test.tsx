import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import DashboardPage from "@/app/page";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

describe("DashboardPage", () => {
  it("renders real metrics from the API, not hardcoded numbers", async () => {
    server.use(
      http.get("http://localhost:8000/api/dashboard/metrics", () =>
        HttpResponse.json({
          total_discoveries: 42,
          new_today: 7,
          missions_by_status: { inbox: 2, completed: 1 },
          skills_by_level: { beginner: 3 },
        }),
      ),
      http.get("http://localhost:8000/api/discoveries", () =>
        HttpResponse.json({ items: [], total: 0, page: 1, page_size: 3 }),
      ),
      http.get("http://localhost:8000/api/missions", () => HttpResponse.json([])),
      http.get("http://localhost:8000/api/briefings/latest", () =>
        HttpResponse.json({ error: { code: "not_found", message: "No briefing" } }, { status: 404 }),
      ),
      http.get("http://localhost:8000/api/source-runs", () => HttpResponse.json([])),
    );

    renderWithProviders(<DashboardPage />);

    expect(await screen.findByText("42")).toBeInTheDocument();
    expect(await screen.findByText("7")).toBeInTheDocument();
  });
});
