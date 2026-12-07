import { fireEvent, screen, waitFor } from "@testing-library/react";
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
          provider: "gemini",
          model: "gemini-2.5-flash",
          endpoint: "",
          key_configured: false,
          llm_configured: false,
          enabled_source_slugs: ["github"],
          available_source_slugs: ["hacker_news", "arxiv", "github", "huggingface", "openai_news", "google_ai_blog"],
          career_interests: [{ name: "Power BI", level: "not_assessed", priority: 5 }],
          daily_time_budget_minutes: 45,
        }),
      ),
      http.get("http://localhost:8000/api/source-runs", () => HttpResponse.json([])),
    );

    renderWithProviders(<SettingsPage />);

    expect(await screen.findByText(/llm not configured/i)).toBeInTheDocument();
  });

  it("saves the enabled research source selection", async () => {
    let savedSources: string[] | null = null;
    server.use(
      http.get("http://localhost:8000/api/settings", () =>
        HttpResponse.json({
          scheduler_hour: 8,
          scheduler_minute: 0,
          timezone: "Asia/Karachi",
          provider: "template",
          model: "deterministic",
          endpoint: "",
          key_configured: false,
          llm_configured: false,
          enabled_source_slugs: ["github"],
          available_source_slugs: ["hacker_news", "arxiv", "github", "huggingface", "openai_news", "google_ai_blog"],
          career_interests: [{ name: "Power BI", level: "not_assessed", priority: 5 }],
          daily_time_budget_minutes: 45,
        }),
      ),
      http.get("http://localhost:8000/api/source-runs", () => HttpResponse.json([])),
      http.put("http://localhost:8000/api/settings", async ({ request }) => {
        const body = (await request.json()) as { enabled_source_slugs: string[] };
        savedSources = body.enabled_source_slugs;
        return HttpResponse.json({
          scheduler_hour: 8,
          scheduler_minute: 0,
          timezone: "Asia/Karachi",
          provider: "template",
          model: "deterministic",
          endpoint: "",
          key_configured: false,
          llm_configured: false,
          enabled_source_slugs: body.enabled_source_slugs,
          available_source_slugs: ["hacker_news", "arxiv", "github", "huggingface", "openai_news", "google_ai_blog"],
          career_interests: [{ name: "Power BI", level: "not_assessed", priority: 5 }],
          daily_time_budget_minutes: 45,
        });
      }),
    );

    renderWithProviders(<SettingsPage />);
    fireEvent.click(await screen.findByRole("checkbox", { name: /arxiv/i }));
    fireEvent.click(screen.getByRole("button", { name: /save source selection/i }));

    await waitFor(() => {
      expect(savedSources).toEqual(["github", "arxiv"]);
    });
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
