import { fireEvent, screen, waitFor } from "@testing-library/react";
import { http, HttpResponse } from "msw";
import { describe, expect, it } from "vitest";

import { DiscoveryCard } from "@/components/discoveries/discovery-card";
import { MissionBoard } from "@/components/missions/mission-board";
import { MissionDetail } from "@/components/missions/mission-detail";
import type { Discovery, Mission } from "@/lib/types";

import { server } from "./mocks/server";
import { renderWithProviders } from "./test-utils";

const SAMPLE_DISCOVERY: Discovery = {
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
  source_slug: "github",
  is_bookmarked: false,
  is_read: false,
  repository_language: null,
  repository_stars: null,
  repository_activity_at: null,
  repository_owner: null,
  repository_forks: null,
  repository_license: null,
  repository_topics: [],
  career_relevance_score: 70,
  career_relevance_reason: "Matches your selected interests: SQL.",
  matched_interests: ["SQL"],
  recommended_action: "Explore",
  estimated_learning_minutes: 45,
  age_label: "Recent",
  is_stale: false,
};

function sampleMission(overrides: Partial<Mission> = {}): Mission {
  return {
    id: 1,
    discovery_id: null,
    title: "Build a RAG demo",
    objective: "Practice RAG",
    use_case: "BI search",
    prerequisites: "",
    required_tools: [],
    plan_steps: ["Step one", "Step two"],
    code_deliverables: "",
    tests_and_acceptance: "",
    size: "normal",
    difficulty: "medium",
    estimated_hours: 3,
    status: "inbox",
    priority: 0,
    created_at: "2026-01-01T00:00:00Z",
    deadline_at: "2026-01-02T00:00:00Z",
    scheduled_for: null,
    time_spent_minutes: 0,
    completion_notes: null,
    documentation_links: [],
    known_costs: null,
    portfolio_potential: null,
    skill_tag: null,
    acceptance_criteria: [
      { id: 1, description: "Criterion A", is_met: false },
      { id: 2, description: "Criterion B", is_met: false },
    ],
    ...overrides,
  };
}

describe("Missions", () => {
  it("creates a mission from a discovery", async () => {
    let submitted: { discovery_id?: number; source_url?: string } | null = null;
    server.use(
      http.post("http://localhost:8000/api/missions", async ({ request }) => {
        submitted = (await request.json()) as { discovery_id?: number; source_url?: string };
        return HttpResponse.json(sampleMission());
      }),
    );

    renderWithProviders(<DiscoveryCard discovery={SAMPLE_DISCOVERY} />);
    fireEvent.click(screen.getByRole("button", { name: /add to my plan/i }));
    fireEvent.click(screen.getByRole("button", { name: /save task linked to this source/i }));

    await waitFor(() => {
      expect(submitted?.discovery_id).toBe(SAMPLE_DISCOVERY.id);
      expect(submitted?.source_url).toBe(SAMPLE_DISCOVERY.url);
    });
  });

  it("updates status and moves the mission to a different board column", async () => {
    let lastBody: { status?: string } | null = null;
    server.use(
      http.post("http://localhost:8000/api/missions/1/status", async ({ request }) => {
        lastBody = (await request.json()) as { status?: string };
        return HttpResponse.json(sampleMission({ status: lastBody.status as Mission["status"] }));
      }),
    );

    renderWithProviders(<MissionBoard missions={[sampleMission()]} />);

    fireEvent.change(screen.getByLabelText(/status for build a rag demo/i), {
      target: { value: "in_progress" },
    });

    await waitFor(() => expect(lastBody?.status).toBe("in_progress"));
  });

  it("tracks acceptance criteria individually", async () => {
    const calls: { criterionId: string; body: { is_met: boolean } }[] = [];
    server.use(
      http.get("http://localhost:8000/api/missions/1", () => HttpResponse.json(sampleMission())),
      http.post("http://localhost:8000/api/missions/1/criteria/:criterionId", async ({ params, request }) => {
        calls.push({
          criterionId: params.criterionId as string,
          body: (await request.json()) as { is_met: boolean },
        });

        return HttpResponse.json(sampleMission());
      }),
      http.post("http://localhost:8000/api/missions/1/status", () => HttpResponse.json(sampleMission())),
    );

    renderWithProviders(<MissionDetail missionId={1} />);
    await screen.findByText("Criterion A");

    fireEvent.click(screen.getByLabelText("Criterion A"));

    await waitFor(() => {
      expect(calls).toHaveLength(1);
      expect(calls[0].criterionId).toBe("1");
      expect(calls[0].body.is_met).toBe(true);
    });
  });

  it("requires checked criteria and persisted evidence before completing a mission", async () => {
    let criteria = sampleMission().acceptance_criteria;
    let completionBody: { status?: string; completion_notes?: string } | null = null;
    server.use(
      http.get("http://localhost:8000/api/missions/1", () => HttpResponse.json(sampleMission({ acceptance_criteria: criteria }))),
      http.post("http://localhost:8000/api/missions/1/criteria/:criterionId", async ({ params, request }) => {
        const body = (await request.json()) as { is_met: boolean };
        criteria = criteria.map((criterion) =>
          criterion.id === Number(params.criterionId) ? { ...criterion, is_met: body.is_met } : criterion,
        );
        return HttpResponse.json(sampleMission({ acceptance_criteria: criteria }));
      }),
      http.post("http://localhost:8000/api/missions/1/status", async ({ request }) => {
        completionBody = (await request.json()) as { status?: string; completion_notes?: string };
        return HttpResponse.json(sampleMission({ status: "completed" }));
      }),
    );

    renderWithProviders(<MissionDetail missionId={1} />);
    const complete = await screen.findByRole("button", { name: /submit evidence & complete/i });
    expect(complete).toBeDisabled();

    fireEvent.click(screen.getByLabelText("Criterion A"));
    await waitFor(() => expect(criteria[0].is_met).toBe(true));
    fireEvent.click(screen.getByLabelText("Criterion B"));
    await waitFor(() => expect(criteria[1].is_met).toBe(true));
    fireEvent.change(screen.getByLabelText(/completion evidence/i), {
      target: { value: "Built and tested the prototype; all acceptance checks passed." },
    });
    fireEvent.click(complete);

    await waitFor(() => {
      expect(completionBody?.status).toBe("completed");
      expect(completionBody?.completion_notes).toContain("all acceptance checks passed");
    });
  });

  it("displays the deadline in Karachi time", async () => {
    server.use(
      http.get("http://localhost:8000/api/missions/1", () =>
        HttpResponse.json(sampleMission({ deadline_at: "2026-01-02T00:00:00Z" })),
      ),
      http.post("http://localhost:8000/api/missions/1/status", () => HttpResponse.json(sampleMission())),
    );

    renderWithProviders(<MissionDetail missionId={1} />);

    expect(await screen.findByText(/05:00/)).toBeInTheDocument();
  });
});
