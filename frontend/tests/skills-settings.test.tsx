import { screen } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import HistoryPage from "@/app/history/page";
import SettingsPage from "@/app/settings/page";
import SkillsPage from "@/app/skills/page";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

describe("Skills and Settings", () => {
  it("renders real skill levels, not mock data", async () => {
    server.use(
      http.get("http://localhost:8000/api/skills", () =>
        HttpResponse.json([
          { id: 1, name: "Rag", category: "rag", level: "developing", updated_at: "2026-01-01T00:00:00Z" },
        ]),
      ),
      http.get("http://localhost:8000/api/skills/roadmap", () =>
        HttpResponse.json({ thirty_day: ["Study agents"], sixty_day: [], ninety_day: [] }),
      ),
    );

    renderWithProviders(<SkillsPage />);

    expect(await screen.findByText(/rag: developing/i)).toBeInTheDocument();
  });

  it("shows an LLM-not-configured banner when no key is set", async () => {
    server.use(
      http.get("http://localhost:8000/api/settings", () =>
        HttpResponse.json({
          scheduler_hour: 8,
          scheduler_minute: 0,
          timezone: "Asia/Karachi",
          llm_configured: false,
          enabled_source_slugs: ["github"],
        }),
      ),
    );

    renderWithProviders(<SettingsPage />);

    expect(await screen.findByText(/llm not configured/i)).toBeInTheDocument();
  });

  it("lists real source and scheduler runs in history", async () => {
    server.use(
      http.get("http://localhost:8000/api/source-runs", () =>
        HttpResponse.json([
          {
            id: 1,
            source_id: 1,
            started_at: "2026-01-01T03:00:00Z",
            finished_at: "2026-01-01T03:01:00Z",
            status: "success",
            items_found: 5,
            items_new: 2,
            error_message: null,
          },
        ]),
      ),
      http.get("http://localhost:8000/api/settings/scheduler-runs", () =>
        HttpResponse.json([
          {
            id: 1,
            job_name: "daily_collection_and_briefing",
            started_at: "2026-01-01T03:00:00Z",
            finished_at: "2026-01-01T03:02:00Z",
            status: "success",
            detail: null,
          },
        ]),
      ),
      http.get("http://localhost:8000/api/missions", () => HttpResponse.json([])),
    );

    renderWithProviders(<HistoryPage />);

    expect(await screen.findByText(/2 new/i)).toBeInTheDocument();
    expect(await screen.findByText("daily_collection_and_briefing")).toBeInTheDocument();
  });
});
