import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import BriefingPage from "@/app/briefing/page";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

describe("BriefingPage", () => {
  it("renders briefing sections and a generate button", async () => {
    server.use(
      http.get("http://localhost:8000/api/briefings/latest", () =>
        HttpResponse.json({
          id: 1,
          briefing_date: "2026-01-01",
          generated_at: "2026-01-01T03:00:00Z",
          headline_discovery_ids: [1],
          model_releases: ["Model X"],
          repos_to_explore: ["repo/x"],
          papers: ["Paper Y"],
          recommended_resource: { url: "https://example.com" },
          concept_to_study: "RAG",
          mission_discovery_id: 1,
          low_priority_ids: [],
          llm_used: false,
        }),
      ),
    );

    renderWithProviders(<BriefingPage />);

    expect(await screen.findByText("RAG")).toBeInTheDocument();
    expect(screen.getByText("Model X")).toBeInTheDocument();
    expect(screen.getByText("Paper Y")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /generate/i })).toBeInTheDocument();
  });
});
