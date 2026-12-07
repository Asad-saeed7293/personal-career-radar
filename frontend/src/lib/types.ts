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
  source_slug: string | null;
  is_bookmarked: boolean;
  is_read: boolean;
  is_dismissed: boolean;
  repository_language: string | null;
  repository_stars: number | null;
  repository_activity_at: string | null;
  repository_owner?: string | null;
  repository_forks?: number | null;
  repository_license?: string | null;
  repository_topics?: string[];
  career_relevance_score?: number;
  career_relevance_reason?: string;
  matched_interests?: string[];
  recommended_action?: string;
  estimated_learning_minutes?: number;
  age_label?: string;
  is_stale?: boolean;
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
  generation_provider: string;
  acceptance_criteria: AcceptanceCriterion[];
  discovery?: Pick<Discovery, "id" | "title" | "url" | "category" | "published_at"> | null;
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
  outcome?: string;
  estimated_minutes?: number;
  deadline_at?: string;
  status?: MissionStatus;
  completion_notes?: string;
  source_url?: string;
  recommended_action?: string;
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
  generation_provider: string;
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
  provider: "template" | "openai" | "anthropic" | "openai_compatible" | "gemini" | "ollama";
  model: string;
  endpoint: string;
  key_configured: boolean;
  account_key_configured: boolean;
  llm_configured: boolean;
  enabled_source_slugs: string[];
  available_source_slugs: string[];
  career_interests: CareerInterest[];
  daily_time_budget_minutes: number;
}

export interface CareerInterest {
  name: string;
  level: "not_assessed" | "beginner" | "developing" | "competent" | "proficient";
  priority: number;
}

export interface AIProviderHealth {
  provider: string;
  model: string;
  configured: boolean;
  healthy: boolean;
  message: string;
}

export interface SourceRun {
  id: number;
  source_id: number;
  source_slug?: string | null;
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
