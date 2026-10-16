export interface AcceptanceCriterion {
  id: number;
  description: string;
  is_met: boolean;
}

export interface Discovery {
  id: number;
  source_id: number;
  external_id: string | null;
  title: string;
  url: string;
  category: string;
  published_at: string | null;
  first_seen_at: string;
  last_seen_at: string;
  summary: string;
  relevance_score: number;
  score_breakdown: Record<string, number>;
  implementation_potential: string;
}

export interface DiscoveryListResponse {
  items: Discovery[];
  total: number;
  page: number;
  page_size: number;
}

export interface SourceRunSummary {
  source_slug: string;
  status: string;
  items_found: number;
  items_new: number;
  error_message: string | null;
}

export interface RefreshSummary {
  runs: SourceRunSummary[];
  total_new: number;
}

export interface DashboardMetrics {
  total_discoveries: number;
  new_today: number;
  missions_by_status: Record<string, number>;
  skills_by_level: Record<string, number>;
}

export type MissionStatus = "inbox" | "ready" | "in_progress" | "blocked" | "completed" | "skipped";

export interface Mission {
  id: number;
  discovery_id: number | null;
  title: string;
  objective: string;
  use_case: string;
  prerequisites: string;
  required_tools: string[];
  plan_steps: string[];
  code_deliverables: string;
  tests_and_acceptance: string;
  size: string;
  difficulty: string;
  estimated_hours: number;
  status: MissionStatus;
  priority: number;
  created_at: string;
  deadline_at: string;
  scheduled_for: string | null;
  time_spent_minutes: number;
  completion_notes: string | null;
  documentation_links: string[];
  known_costs: string | null;
  portfolio_potential: string | null;
  skill_tag: string | null;
  acceptance_criteria: AcceptanceCriterion[];
}

export interface MissionCreatePayload {
  discovery_id?: number | null;
  title: string;
  objective: string;
  use_case: string;
  prerequisites?: string;
  required_tools?: string[];
  plan_steps?: string[];
  code_deliverables?: string;
  tests_and_acceptance?: string;
  size?: string;
  difficulty?: string;
  estimated_hours?: number;
  priority?: number;
  documentation_links?: string[];
  known_costs?: string | null;
  portfolio_potential?: string | null;
  skill_tag?: string | null;
  acceptance_criteria?: string[];
}

export interface Skill {
  id: number;
  name: string;
  category: string;
  level: "beginner" | "developing" | "competent" | "proficient";
  updated_at: string;
}

export interface RoadmapResponse {
  thirty_day: string[];
  sixty_day: string[];
  ninety_day: string[];
}

export interface Reminder {
  id: number;
  mission_id: number;
  due_at: string;
  question: string;
  is_done: boolean;
}

export interface Briefing {
  id: number;
  briefing_date: string;
  generated_at: string;
  headline_discovery_ids: number[];
  model_releases: string[];
  repos_to_explore: string[];
  papers: string[];
  recommended_resource: { url: string } | null;
  concept_to_study: string;
  mission_discovery_id: number | null;
  low_priority_ids: number[];
  llm_used: boolean;
}

export interface Project {
  id: number;
  mission_id: number | null;
  title: string;
  description: string;
  repo_url: string | null;
  tags: string[];
  created_at: string;
}

export interface AppSettings {
  scheduler_hour: number;
  scheduler_minute: number;
  timezone: string;
  llm_configured: boolean;
  enabled_source_slugs: string[];
}

export interface SourceRun {
  id: number;
  source_id: number;
  started_at: string;
  finished_at: string | null;
  status: string;
  items_found: number;
  items_new: number;
  error_message: string | null;
}

export interface SchedulerRun {
  id: number;
  job_name: string;
  started_at: string;
  finished_at: string | null;
  status: string;
  detail: string | null;
}
