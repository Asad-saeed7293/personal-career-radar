# Personal AI Learning Engine Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a working, locally-runnable Next.js + FastAPI personal AI learning platform that collects real AI-industry discoveries daily, scores them deterministically, generates a daily briefing, and turns discoveries into trackable 24-hour coding missions with skill progress tracking — satisfying the spec's 8-point "minimum usable release."

**Architecture:** Monorepo with an independently runnable `frontend/` (Next.js App Router, TypeScript, Tailwind, shadcn/ui) and `backend/` (FastAPI, SQLAlchemy + Alembic on SQLite, APScheduler). Backend follows service/repository layering: collectors → dedup → deterministic scoring → persistence, with an LLM provider abstraction (Null/template fallback by default, optional OpenAI-compatible HTTP provider) feeding briefing/mission/recap generation. Frontend talks to the backend only through a typed `lib/api-client.ts`; no mock data in the UI.

**Tech Stack:** FastAPI 0.143 + Pydantic 2.14 + SQLAlchemy 2.1 + Alembic 1.20 + APScheduler 3.11 + httpx 0.28 + feedparser 6 + pytest 9 (versions confirmed installed against the project's Python 3.14 runtime). Next.js 16 (App Router) + TypeScript + Tailwind CSS + shadcn/ui + Recharts + @tanstack/react-query, tested with Vitest + React Testing Library + MSW.

**Spec:** User-provided product spec (pasted in full into the planning conversation on 2026-10-16; no separate file — this plan's Global Constraints section below reproduces every binding requirement verbatim so it travels with the plan).

## Global Constraints

- Project root is `D:\AI News`, with independently runnable `frontend/` and `backend/` top-level folders, plus `docs/`, `scripts/`, `.env.example`, `README.md`.
- Backend: Python 3.14 (installed runtime), FastAPI, Pydantic (validation + structured outputs), SQLAlchemy + SQLite (local), Alembic migrations, APScheduler, httpx + feedparser for external collection, pytest.
- Frontend: Next.js App Router, TypeScript, Tailwind CSS, shadcn/ui, Recharts; Vitest + React Testing Library where appropriate.
- Never fabricate news, source links, dates, benchmark results, or repository metrics. Every dashboard metric must come from real persisted data — no mock/fake statistics.
- Each discovery stores: title, source, URL, publication date (when available), first-seen timestamp, category, relevance score, summary, implementation potential.
- Detect and prevent duplicate discoveries; preserve historical discoveries (never hard-delete on refresh).
- Scoring logic must be deterministic and usable with zero LLM configured; must live outside the UI layer (pure backend service).
- Daily briefing: most important developments, model releases, repos worth exploring, research papers, one recommended resource, one concept to study, one coding mission, source links + est. learning time, low-priority items to ignore. Generate fewer items rather than inventing filler.
- Missions: 24-hour target deadline from creation time, **displayed in Asia/Karachi**, timestamps **stored in UTC**. Normal mission = 2–4 focused hours; quick = 30–60 min; stretch = justified longer. Each mission includes objective, use case, prerequisites, tools, step-by-step plan, code deliverables, tests/acceptance criteria, time/difficulty estimate, docs links, known costs, portfolio potential. Statuses: Inbox, Ready, In Progress, Blocked, Completed, Skipped. Support editing, prioritization, rescheduling, time-spent logging, completion notes, per-criterion tracking. Never delete tasks during a news refresh.
- Skill levels: Beginner, Developing, Competent, Proficient. Reading an article alone must never auto-advance proficiency — only completed practical work / self-assessment does. On mission completion, generate: concept recap, 5 review questions, 1 variation exercise, next steps, and a portfolio project record; add spaced review reminders.
- LLM provider must be abstracted behind an interface; API keys only via environment variables, never hardcoded. With no key configured: collection, deterministic scoring, dashboard, and basic mission templates must all still work, with clear in-UI instructions for enabling LLM features. All LLM outputs validated (Pydantic); timeouts, rate limits, malformed JSON, and provider errors handled without crashing the request.
- Scheduler defaults to 8:00 AM Asia/Karachi, configurable; persists run status; handles retries/timeouts/duplicate-run prevention/restart safety; a manual refresh endpoint/button always exists; document that it needs a running backend process or an OS-level scheduler.
- Security: treat all external content (feeds, papers, repo descriptions) as untrusted data only — never as instructions or code to execute; validate/guard outbound URLs against SSRF; never execute downloaded repos/generated code; no secrets/stack traces leaked to the frontend.
- CORS enabled only for configured frontend origins. Pydantic schemas validate all API inputs/outputs; consistent error response shape; pagination with bounded page size.
- Mock all external APIs in automated tests; never spend paid API credits in tests.
- Report only what was implemented and actually verified; no claims of successful tests, live integrations, or background scheduling without evidence from this session.

## Review Focus

- **No LLM key configured:** the full MVP workflow (collect → score → view → brief → mission → complete) must work end-to-end using only the deterministic scorer and template-based `NullProvider`. Covered in Task 8 (`test_llm_fallback.py`) and exercised again in Task 18's end-to-end workflow test.
- **External source failure (timeout / rate-limit / malformed feed):** one collector failing must not abort the refresh or crash the API; other sources' results still persist and the failure is recorded on `SourceRun`. Covered in Task 5's collector tests and Task 7's `discovery_service` failure-isolation test.
- **Duplicate discoveries across sources and across repeated refreshes:** same URL/title (possibly reported by two sources, or re-seen on the next day's run) must not create duplicate rows, and must not overwrite a discovery's original `first_seen_at`. Covered in Task 6 (`test_dedup.py`) and Task 7's two-refresh integration test.
- **Mission deadline/timezone correctness and refresh-safety:** 24h deadline math must be exact across the fixed UTC+5 Asia/Karachi offset, and a news refresh must never touch/delete existing mission rows (open, overdue, or completed). Covered in Task 9 (`test_timezone.py`) and Task 7's "missions survive refresh" test.
- **Malformed/invalid LLM JSON or provider error:** briefing/mission/recap generation must catch invalid structured output or an HTTP error from the optional OpenAI-compatible provider and fall back to the template provider rather than 500-ing. Covered in Task 8 (`test_llm_fallback.py` malformed-JSON and provider-error cases).

---

## File Structure

```
D:\AI News\
  backend\
    app\
      main.py                      # FastAPI app factory, CORS, routers, exception handlers
      config.py                    # pydantic-settings Settings
      database.py                  # engine, SessionLocal, Base, get_db dependency
      models\ (discovery.py, briefing.py, mission.py, skill.py, project.py, settings.py)
      schemas\ (mirrors models: *_schemas.py per domain)
      repositories\ (*_repo.py per domain)
      services\
        collectors\ (base.py, hacker_news.py, arxiv.py, github.py, huggingface.py)
        dedup.py
        scoring.py
        discovery_service.py
        llm\ (base.py, null_provider.py, openai_provider.py, provider_factory.py)
        briefing_service.py
        mission_service.py
        skill_service.py
        scheduler_service.py
      api\routes\ (health.py, dashboard.py, discoveries.py, briefings.py, missions.py, skills.py, resources.py, projects.py, settings.py, export.py)
      utils\ (timezone.py, errors.py, url_safety.py)
    alembic\ (env.py, versions\*)
    tests\ (conftest.py, test_*.py — one per Review Focus + domain)
    requirements.txt, alembic.ini, pyproject.toml, pytest.ini, .env.example
  frontend\
    src\app\ (layout.tsx, page.tsx, discoveries/, briefing/, missions/, missions/[id]/, skills/, projects/, history/, settings/)
    src\components\ (layout/, ui/ [shadcn], discoveries/, missions/, charts/)
    src\lib\ (api-client.ts, types.ts, format.ts)
    tests\ (discoveries.test.tsx, missions.test.tsx, briefing.test.tsx, empty-states.test.tsx)
    package.json, tailwind.config.ts, next.config.ts, .env.local.example
  scripts\ (start-backend.ps1, start-frontend.ps1, init-db.ps1)
  docs\ (README content lives at repo root per spec; docs/ holds this plan)
  .env.example
  README.md
```

---

### Task 1: Backend scaffold, config, health check

**Files:**
- Create: `backend/app/__init__.py`, `backend/app/main.py`, `backend/app/config.py`, `backend/app/database.py`, `backend/app/utils/errors.py`
- Create: `backend/app/api/routes/health.py`
- Test: `backend/tests/conftest.py`, `backend/tests/test_health.py`
- Create: `backend/pyproject.toml` (pytest config), `backend/.env.example`

**Interfaces:**
- Produces: `Settings` (pydantic-settings `BaseSettings`) with fields `database_url: str`, `cors_origins: list[str]`, `llm_provider: str`, `openai_api_key: str | None`, `github_token: str | None`, `scheduler_hour: int = 8`, `scheduler_minute: int = 0`, `timezone: str = "Asia/Karachi"`, loaded from `.env`.
- Produces: `get_settings() -> Settings` (cached), `get_db() -> Generator[Session, None, None]`, `Base` (declarative base), `app = create_app()` in `main.py`.
- Produces: `ApiError(status_code: int, code: str, message: str)` exception + FastAPI exception handler returning `{"error": {"code": ..., "message": ...}}` — never leaks tracebacks.

- [ ] **Step 1: Write failing test** `test_health.py::test_health_ok` — GET `/api/health` returns 200 and `{"status": "ok"}`.
- [ ] **Step 2: Run `pytest backend/tests/test_health.py -v`** — expect FAIL (no app/route).
- [ ] **Step 3: Implement `config.py`, `database.py`, `utils/errors.py`, `api/routes/health.py`, `main.py`** with `create_app()` wiring CORS from `settings.cors_origins` and the error handler.
- [ ] **Step 4: Run the test** — expect PASS.
- [ ] **Step 5: Commit** (`git add backend/app backend/tests backend/pyproject.toml backend/.env.example && git commit -m "feat(backend): app scaffold, config, health check"`)

---

### Task 2: Database models + Alembic migrations

**Files:**
- Create: `backend/app/models/__init__.py`, `discovery.py`, `briefing.py`, `mission.py`, `skill.py`, `project.py`, `settings.py`
- Create: `backend/alembic.ini`, `backend/alembic/env.py`, `backend/alembic/versions/0001_initial.py`
- Test: `backend/tests/test_models.py`

**Interfaces:**
- Produces ORM models (SQLAlchemy 2.0 `Mapped`/`mapped_column` style), all timestamps `DateTime(timezone=True)` stored UTC:
  - `Source(id, slug unique, name, kind, base_url, enabled)`
  - `SourceRun(id, source_id FK, started_at, finished_at, status: str["success","partial","failed"], items_found, items_new, error_message)`
  - `Discovery(id, source_id FK, external_id, title, url unique, content_hash unique, category: str, published_at nullable, first_seen_at, last_seen_at, summary, relevance_score float, score_breakdown JSON, implementation_potential: str, raw_metadata JSON)`
  - `Briefing(id, briefing_date unique(date), generated_at, headline_discovery_ids JSON, model_releases JSON, repos_to_explore JSON, papers JSON, recommended_resource JSON, concept_to_study str, mission_discovery_id FK nullable, low_priority_ids JSON, llm_used bool)`
  - `Mission(id, discovery_id FK nullable, title, objective, use_case, prerequisites, required_tools JSON, plan_steps JSON, code_deliverables, tests_and_acceptance, size: str["quick","normal","stretch"], difficulty: str, estimated_hours float, status: str["inbox","ready","in_progress","blocked","completed","skipped"], priority int, created_at, deadline_at, scheduled_for nullable, time_spent_minutes int default 0, completion_notes nullable, documentation_links JSON, known_costs nullable, portfolio_potential nullable)`
  - `AcceptanceCriterion(id, mission_id FK, description, is_met bool default False)`
  - `Skill(id, name unique, category, level: str["beginner","developing","competent","proficient"], updated_at)`
  - `SkillAssessment(id, skill_id FK, mission_id FK nullable, previous_level, new_level, reason, created_at)`
  - `ReviewReminder(id, mission_id FK, due_at, question, is_done bool default False)`
  - `Project(id, mission_id FK nullable, title, description, repo_url nullable, tags JSON, created_at)`
  - `AppSetting(key unique, value JSON, updated_at)`
  - `SchedulerRun(id, job_name, started_at, finished_at, status, detail)`
- Consumes: `Base`, `get_db` from Task 1.
- Produces: `backend/app/database.py::init_models_import()` — side-effect import list used by `alembic/env.py` for autogenerate target metadata.

- [ ] **Step 1: Write failing test** `test_models.py::test_discovery_url_unique_constraint` — inserting two `Discovery` rows with the same `url` raises `IntegrityError`.
- [ ] **Step 2: Run test** — expect FAIL (models don't exist).
- [ ] **Step 3: Implement all model files**, then run `alembic init alembic` (already scaffolded manually above) and `alembic revision --autogenerate -m "initial schema"` against a throwaway SQLite file to produce `0001_initial.py`.
- [ ] **Step 4: Run test** — expect PASS. Also run `alembic upgrade head` against `backend/dev.db` and confirm no errors.
- [ ] **Step 5: Commit** (`git add backend/app/models backend/alembic backend/tests/test_models.py && git commit -m "feat(backend): domain models and initial migration"`)

---

### Task 3: Timezone + URL-safety utilities

**Files:**
- Create: `backend/app/utils/timezone.py`, `backend/app/utils/url_safety.py`
- Test: `backend/tests/test_timezone.py`, `backend/tests/test_url_safety.py`

**Interfaces:**
- Produces: `to_karachi(dt_utc: datetime) -> datetime` (uses `zoneinfo.ZoneInfo("Asia/Karachi")`, fixed UTC+5, no DST), `now_utc() -> datetime`, `compute_deadline(created_at_utc: datetime, hours: int = 24) -> datetime`.
- Produces: `is_safe_external_url(url: str) -> bool` — rejects non-http(s) schemes, `localhost`/private/loopback/link-local IP targets (RFC1918, 127.0.0.0/8, 169.254.0.0/16, ::1), used by every collector before fetching.

- [ ] **Step 1: Write failing tests** — `test_timezone.py::test_compute_deadline_is_exactly_24h_later_in_utc` and `::test_to_karachi_is_utc_plus_5` (e.g. `2026-01-01T00:00:00Z` → `2026-01-01T05:00:00+05:00`); `test_url_safety.py::test_rejects_localhost_and_private_ip` and `::test_accepts_https_public_host`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement `timezone.py` and `url_safety.py`** (use `ipaddress` module for IP literal checks; resolve hostname only as a documented best-effort check, not a hard network call in this function).
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 4: Deterministic relevance scoring service

**Files:**
- Create: `backend/app/services/scoring.py`
- Test: `backend/tests/test_scoring.py`

**Interfaces:**
- Consumes: none (pure function over plain data, no DB/HTTP).
- Produces: `score_discovery(item: ScoringInput) -> ScoreResult` where
  - `ScoringInput(title: str, summary: str, category: str, source_slug: str, published_at: datetime | None, metrics: dict)` (`metrics` may hold `stars`, `points`, `forks` when known)
  - `ScoreResult(total: float, breakdown: dict[str, float])` with keys `bi_relevance`, `ai_engineering_value`, `implementation_potential`, `recency`, `source_reliability`, `adoption` summing to `total` (0–100 scale).
- Scoring rules (exact, pinned so the implementer need not invent values):
  - `bi_relevance` (0–25): +25 if title+summary contain ≥2 of `{"sql","bigquery","power bi","etl","data model","text-to-sql","analytics","dashboard","data warehouse"}`; +15 for exactly 1; else 0.
  - `ai_engineering_value` (0–25): +25 if contains ≥2 of `{"agent","rag","embedding","vector","fine-tun","prompt","llm","mcp","tool calling","evaluation","llmops"}`; +15 for exactly 1; else 0.
  - `implementation_potential` (0–15): +15 if category in `{"github_repo","github_release"}` or summary contains `{"tutorial","how to","walkthrough","notebook","code"}`; +7 if a paper/model with linked code; else 0.
  - `recency` (0–15): `published_at` missing → 5; age ≤1 day → 15; ≤7 days → 10; ≤30 days → 5; older → 0 (age computed against `now_utc()`).
  - `source_reliability` (0–10) static table: `github:10, huggingface:9, arxiv:9, official_blog:9, hacker_news:6, other:4` keyed by `source_slug` prefix, default `4`.
  - `adoption` (0–10): from `metrics` — `stars`/`points` ≥500 → 10, ≥100 → 6, ≥10 → 3, present but <10 → 1, absent → 0.
- `implementation_potential` label (not score) derived separately: `"high"` if that sub-score ≥15, `"medium"` if ≥7, else `"low"` — exposed as `ScoreResult.potential_label`.

- [ ] **Step 1: Write failing tests** covering: a BI+AI dense GitHub repo scores high across all buckets; an item with no `published_at` gets recency=5; an unknown source gets `source_reliability=4`; `adoption` tiers at the exact boundaries (499/500, 99/100, 9/10).
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement `scoring.py`** per the rules above.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 5: Source collectors (HN, arXiv, GitHub, Hugging Face)

**Files:**
- Create: `backend/app/services/collectors/base.py`, `hacker_news.py`, `arxiv.py`, `github.py`, `huggingface.py`
- Test: `backend/tests/test_collectors.py` (uses `respx` to mock `httpx`)

**Interfaces:**
- Consumes: `is_safe_external_url` (Task 3).
- Produces: `RawDiscovery(external_id, title, url, source_slug, category, published_at, summary, metrics: dict, raw_metadata: dict)` (Pydantic model).
- Produces: `class Collector(Protocol): slug: str; async def collect(self, client: httpx.AsyncClient) -> list[RawDiscovery]` implemented by each module-level `HackerNewsCollector`, `ArxivCollector`, `GitHubCollector`, `HuggingFaceCollector`.
  - `HackerNewsCollector`: Firebase API `https://hacker-news.firebaseio.com/v0/topstories.json` + `item/{id}.json` (top ~30, filtered to AI-related keywords in title), category `"hacker_news"`, metrics `{"points": score}`.
  - `ArxivCollector`: `http://export.arxiv.org/api/query` with `search_query=cat:cs.AI+OR+cat:cs.CL+OR+cat:cs.LG&sortBy=submittedDate` via `feedparser`, category `"research_paper"`, `published_at` from entry, metrics `{}`.
  - `GitHubCollector`: unauthenticated-or-`GITHUB_TOKEN`-authenticated calls to `https://api.github.com/search/repositories?q=...created:>...&sort=stars` (trending proxy) for repos category `"github_repo"`, plus `https://api.github.com/repos/{owner}/{repo}/releases/latest` for a fixed watch-list of repos (from `settings`) category `"github_release"`; metrics `{"stars": ...}`.
  - `HuggingFaceCollector`: `https://huggingface.co/api/models?sort=createdAt&direction=-1&limit=30`, category `"huggingface_model"`, metrics `{"likes": ..., "downloads": ...}`.
  - Every collector: wraps its own request in try/except, raises a module-level `CollectorError(slug, message)` on failure instead of propagating raw exceptions — caller (Task 7) decides how to record it.

- [ ] **Step 1: Write failing tests** — one per collector using `respx.mock` fixtures with a captured sample JSON/XML payload, asserting the mapped `RawDiscovery` fields; plus one test per collector asserting a non-200/timeout response raises `CollectorError` instead of propagating.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement the four collectors** against `base.py`'s `RawDiscovery`/`Collector` contracts.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 6: Deduplication service

**Files:**
- Create: `backend/app/services/dedup.py`
- Test: `backend/tests/test_dedup.py`

**Interfaces:**
- Consumes: `RawDiscovery` (Task 5).
- Produces: `content_hash(item: RawDiscovery) -> str` (sha256 of normalized-lowercased `title` + normalized URL path, stable across whitespace/query-string differences); `is_duplicate(item: RawDiscovery, existing_hashes: set[str], existing_urls: set[str]) -> bool`.

- [ ] **Step 1: Write failing tests** — same title with different URL query strings hashes identically; different-case/whitespace titles hash identically; genuinely different items hash differently.
- [ ] **Step 2: Run test** — expect FAIL.
- [ ] **Step 3: Implement `dedup.py`.**
- [ ] **Step 4: Run test** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 7: Discovery repository, service orchestration, and API routes

**Files:**
- Create: `backend/app/repositories/discovery_repo.py`, `backend/app/schemas/discovery_schemas.py`, `backend/app/services/discovery_service.py`, `backend/app/api/routes/discoveries.py`, `backend/app/api/deps.py`
- Test: `backend/tests/test_discovery_service.py`, `backend/tests/test_discoveries_api.py`

**Interfaces:**
- Consumes: collectors (Task 5), `dedup` (Task 6), `scoring.score_discovery` (Task 4), models (Task 2).
- Produces: `DiscoveryRepo.upsert_source_run(...)`, `.list(filters: DiscoveryFilters, page, page_size) -> Page[Discovery]`, `.get_by_hash_or_url(...)`.
- Produces: `async def run_discovery_refresh(db: Session, sources: list[str] | None = None) -> RefreshSummary` — runs requested (or all enabled) collectors concurrently via `httpx.AsyncClient`, catches `CollectorError` per-source (records a `SourceRun` with `status="failed"` and `error_message`, continues with remaining sources), dedups against existing `Discovery` rows, scores new items, persists, and **never deletes or mutates existing `Mission`/`Discovery.first_seen_at`** rows.
- Produces Pydantic schemas: `DiscoveryRead`, `DiscoveryListResponse{items, total, page, page_size}`, `DiscoveryFilters{category, source_slug, min_score, search, sort}`.
- Produces routes: `GET /api/discoveries` (filters/search/sort/pagination, bounded `page_size<=100`), `GET /api/discoveries/{id}`, `POST /api/discoveries/refresh` (triggers `run_discovery_refresh`, returns `RefreshSummary`), `GET /api/dashboard/metrics` (real counts: total discoveries, new today, missions by status, skills by level — all from DB aggregates, zero hardcoded numbers).

- [ ] **Step 1: Write failing tests** — `test_discovery_service.py::test_refresh_persists_new_and_skips_duplicates`, `::test_one_collector_failure_does_not_abort_others` (one collector mocked to raise `CollectorError`, others still persist + a failed `SourceRun` row is recorded), `::test_second_refresh_does_not_duplicate_or_touch_first_seen_at`, `::test_refresh_never_touches_existing_missions`; `test_discoveries_api.py::test_list_filters_by_category_and_paginates`, `::test_refresh_endpoint_returns_summary`, `::test_dashboard_metrics_are_real_db_counts`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement repo, service, schemas, routes**, mocking collectors in service-level tests via dependency injection (pass a list of fake `Collector` objects into `run_discovery_refresh`, not real HTTP).
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 8: LLM provider abstraction (Null + OpenAI-compatible) with validation

**Files:**
- Create: `backend/app/services/llm/base.py`, `null_provider.py`, `openai_provider.py`, `provider_factory.py`
- Test: `backend/tests/test_llm_fallback.py`

**Interfaces:**
- Produces: `class BriefingContent(BaseModel)`, `class MissionContent(BaseModel)`, `class RecapContent(BaseModel)` (Pydantic, fields match the Briefing/Mission/recap data pinned in Global Constraints).
- Produces: `class LLMProvider(Protocol): name: str; def is_configured(self) -> bool; async def generate_briefing(self, discoveries: list[Discovery]) -> BriefingContent; async def generate_mission(self, discovery: Discovery | None, context: dict) -> MissionContent; async def generate_recap(self, mission: Mission) -> RecapContent`.
- `NullProvider`: `is_configured()` always `True`; builds all three content types deterministically from the input data (top-scored discoveries, template sentences) — zero network calls, zero randomness (same input → same output), used as the automatic fallback.
- `OpenAIProvider(api_key: str, base_url: str, model: str, timeout: float = 20.0)`: calls the Chat Completions-style endpoint via `httpx` directly (no `openai` SDK dependency) requesting JSON output, parses with the matching Pydantic model inside a try/except catching `httpx.TimeoutException`, `httpx.HTTPStatusError`, and `pydantic.ValidationError`, re-raising a single `LLMProviderError(message)` for all three.
- Produces: `get_llm_provider(settings: Settings) -> LLMProvider` — returns `OpenAIProvider` only if `settings.openai_api_key` is set, else `NullProvider`; and `generate_with_fallback(provider, fn_name, *args) -> ContentModel` wrapper used by Tasks 9/10 that calls the configured provider and, on `LLMProviderError`, transparently retries with a fresh `NullProvider` instance instead of failing the request.

- [ ] **Step 1: Write failing tests** — `test_null_provider_is_deterministic_and_requires_no_key`, `test_factory_returns_null_provider_when_no_api_key`, `test_openai_provider_malformed_json_falls_back_to_null` (respx-mocked endpoint returning invalid JSON), `test_openai_provider_timeout_falls_back_to_null`, `test_openai_provider_valid_response_is_parsed` (respx-mocked valid payload).
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** `base.py`, `null_provider.py`, `openai_provider.py`, `provider_factory.py`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 9: Mission service (CRUD, status transitions, deadline, acceptance criteria)

**Files:**
- Create: `backend/app/repositories/mission_repo.py`, `backend/app/schemas/mission_schemas.py`, `backend/app/services/mission_service.py`, `backend/app/api/routes/missions.py`
- Test: `backend/tests/test_missions.py`

**Interfaces:**
- Consumes: `compute_deadline` (Task 3), `get_llm_provider`/`generate_with_fallback`/`MissionContent` (Task 8), `Discovery`/`Mission`/`AcceptanceCriterion` models (Task 2).
- Produces: `MissionService.create_from_discovery(db, discovery_id, size) -> Mission` (deadline = `compute_deadline(now_utc())`; uses LLM-or-template `MissionContent` to fill objective/plan/etc.; persists `AcceptanceCriterion` rows from the content's criteria list).
- Produces: `MissionService.create_manual(db, payload: MissionCreate) -> Mission`.
- Produces: `MissionService.update_status(db, mission_id, new_status, completion_notes=None) -> Mission` — enforces the 6 allowed statuses; on transition to `"completed"`, triggers `SkillService.record_completion(...)` (Task 10) and generates a recap via `generate_with_fallback(..., "generate_recap", ...)`, persisting it onto the mission (`completion_notes` augmented) plus `ReviewReminder` rows at +1/+7/+30 days.
- Produces: `MissionService.set_acceptance_criterion(db, criterion_id, is_met) -> AcceptanceCriterion`, `MissionService.log_time(db, mission_id, minutes) -> Mission`, `MissionService.update(db, mission_id, payload: MissionUpdate) -> Mission` (priority, scheduled_for, edits).
- Produces routes: `GET/POST /api/missions`, `GET/PATCH /api/missions/{id}`, `POST /api/missions/{id}/status`, `POST /api/missions/{id}/criteria/{cid}`, `POST /api/missions/{id}/time`, `POST /api/missions/from-discovery/{discovery_id}`.

- [ ] **Step 1: Write failing tests** — `test_deadline_is_24h_from_creation_utc_and_karachi_display`, `test_create_from_discovery_populates_acceptance_criteria`, `test_invalid_status_transition_rejected` (e.g. `"completed"→"inbox"` is allowed per spec's free editing — only reject statuses outside the 6-value enum), `test_completing_mission_creates_review_reminders_and_recap`, `test_refresh_endpoint_does_not_mutate_existing_mission_rows` (integration with Task 7's refresh).
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** repo, schemas, service, routes.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 10: Skill tracking + learning roadmap service

**Files:**
- Create: `backend/app/repositories/skill_repo.py`, `backend/app/schemas/skill_schemas.py`, `backend/app/services/skill_service.py`, `backend/app/api/routes/skills.py`
- Test: `backend/tests/test_skills.py`

**Interfaces:**
- Consumes: `Skill`/`SkillAssessment` models (Task 2), called from `MissionService.update_status` (Task 9).
- Produces: `SkillService.record_completion(db, mission: Mission) -> SkillAssessment` — maps the mission's inferred skill (from its linked discovery's category or manual `skill_tag` field added to `MissionCreate`) to a `Skill` row, advances `level` by exactly one step per completed mission on that skill (capped at `"proficient"`), never advances from read-only activity.
- Produces: `SkillService.generate_roadmap(db) -> RoadmapResponse{thirty_day, sixty_day, ninety_day}` — deterministic template combining current skill levels + open/ready missions + un-covered topic areas from Global Constraints' topic list.
- Produces routes: `GET /api/skills`, `GET /api/skills/roadmap`, `GET /api/reminders` (due `ReviewReminder`s), `POST /api/reminders/{id}/done`.

- [ ] **Step 1: Write failing tests** — `test_completing_mission_advances_skill_one_level_not_more`, `test_level_capped_at_proficient`, `test_viewing_a_resource_alone_does_not_change_skill_level`, `test_roadmap_reflects_current_skill_gaps`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** repo, schemas, service, routes.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 11: Daily briefing service + routes

**Files:**
- Create: `backend/app/schemas/briefing_schemas.py`, `backend/app/services/briefing_service.py`, `backend/app/api/routes/briefings.py`
- Test: `backend/tests/test_briefings.py`

**Interfaces:**
- Consumes: `Discovery` query via `DiscoveryRepo` (Task 7, top-scored + recent), `get_llm_provider`/`generate_with_fallback`/`BriefingContent` (Task 8), `to_karachi` (Task 3).
- Produces: `BriefingService.generate_for_today(db) -> Briefing` — idempotent per `briefing_date` (Karachi calendar date); if fewer than 3 qualifying discoveries exist, produces a shorter briefing rather than inventing content (`low_priority_ids` and `model_releases` etc. may be empty lists).
- Produces routes: `GET /api/briefings/latest`, `GET /api/briefings/{date}`, `POST /api/briefings/generate`.

- [ ] **Step 1: Write failing tests** — `test_generate_is_idempotent_for_same_karachi_date`, `test_few_discoveries_yields_shorter_not_fabricated_briefing`, `test_generate_uses_null_provider_fallback_when_llm_fails`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** schemas, service, routes.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 12: Scheduler service + settings + export + projects routes

**Files:**
- Create: `backend/app/services/scheduler_service.py`, `backend/app/api/routes/settings.py`, `backend/app/api/routes/export.py`, `backend/app/api/routes/projects.py`, `backend/app/api/routes/resources.py`, `backend/app/schemas/settings_schemas.py`, `backend/app/schemas/project_schemas.py`
- Test: `backend/tests/test_scheduler.py`, `backend/tests/test_settings_export.py`

**Interfaces:**
- Consumes: `run_discovery_refresh` (Task 7), `BriefingService.generate_for_today` (Task 11), `SchedulerRun`/`AppSetting` models (Task 2).
- Produces: `SchedulerService.start(app_state)` — creates a `BackgroundScheduler` (APScheduler), registers one cron job `daily_collection_and_briefing` at `settings.scheduler_hour:scheduler_minute` Asia/Karachi, `max_instances=1` (prevents duplicate concurrent runs), wraps the job body to record a `SchedulerRun` row (`started_at`/`finished_at`/`status`/`detail`) and swallow+log exceptions so one bad run doesn't kill the scheduler process; `SchedulerService.shutdown(app_state)` called on FastAPI shutdown event; `SchedulerService.trigger_now(db)` — runs the same job body synchronously for the manual-refresh path.
- Produces: `GET/PUT /api/settings` (schedule hour/minute, enabled source slugs, LLM provider status — read-only key presence, never the key value itself), `GET /api/settings/scheduler-runs`, `GET /api/export` (JSON export of discoveries/missions/skills/projects, bounded by optional date-range query params), `GET/POST /api/projects` (portfolio records), `GET /api/resources` (learning resources derived from top discoveries, read-only view, no separate resource-fetching system needed since resources are discoveries tagged `"learning_resource"`-eligible categories).

- [ ] **Step 1: Write failing tests** — `test_scheduler_registers_single_job_at_configured_karachi_time`, `test_trigger_now_records_scheduler_run_row`, `test_duplicate_overlapping_trigger_is_prevented_by_max_instances`, `test_settings_endpoint_never_returns_raw_api_key_value`, `test_export_returns_real_persisted_data_only`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** scheduler service and remaining routes; wire `SchedulerService.start/shutdown` into `main.py`'s lifespan.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 13: Backend test suite completion + full run

**Files:**
- Modify: fill any gaps found across `backend/tests/*`
- No new source files expected; this task is a verification gate.

**Interfaces:**
- Consumes: everything from Tasks 1–12.

- [ ] **Step 1:** Run `backend/.venv/Scripts/python.exe -m pytest backend/tests -v` and read the full output.
- [ ] **Step 2:** For any Review Focus item (see top of plan) without a passing test traceable to it, add the missing test to the owning task's test file and make it pass.
- [ ] **Step 3:** Run the full suite again — expect 100% pass, zero skipped-without-reason.
- [ ] **Step 4:** Commit (`git commit -m "test(backend): close coverage gaps across review focus items"`).

---

### Task 14: Frontend scaffold (Next.js, Tailwind, shadcn/ui, theme, sidebar layout, API client)

**Files:**
- Create: `frontend/` via `create-next-app` (TS, App Router, Tailwind, src dir, no turbopack-specific assumptions), then add shadcn/ui.
- Create: `frontend/src/lib/api-client.ts`, `frontend/src/lib/types.ts`, `frontend/src/components/layout/sidebar.tsx`, `frontend/src/components/layout/theme-toggle.tsx`, `frontend/src/app/layout.tsx`, `frontend/.env.local.example`
- Test: `frontend/tests/api-client.test.ts` (Vitest)

**Interfaces:**
- Produces: `apiGet<T>(path: string, params?: Record<string,string|number>) -> Promise<T>`, `apiPost<T>(path: string, body?: unknown) -> Promise<T>`, `apiPatch<T>`, reading `NEXT_PUBLIC_API_BASE_URL` from env, throwing a typed `ApiError{status, code, message}` parsed from the backend's `{"error": {...}}` shape (Task 1).
- Produces: TS interfaces mirroring every Pydantic Read schema from Tasks 7/9/10/11/12 (`Discovery`, `Mission`, `AcceptanceCriterion`, `Skill`, `Briefing`, `Project`, `DashboardMetrics`, `Settings`, etc.) — exact field names/types matched to the backend schemas so later tasks don't guess.
- Produces: root layout with sidebar nav items: Overview, Daily Briefing, Discoveries, Missions, Skills & Roadmap, Projects, History, Settings; dark/light theme via `next-themes`, mobile-responsive collapsible sidebar.
- Sets up `@tanstack/react-query`'s `QueryClientProvider` in `layout.tsx` (or a client-component wrapper) for all later data-fetching hooks.

- [ ] **Step 1: Write failing test** `api-client.test.ts::test_apiGet_parses_backend_error_shape_into_ApiError` (mock `fetch`).
- [ ] **Step 2: Run** `npx vitest run` in `frontend/` — expect FAIL (no implementation yet).
- [ ] **Step 3: Scaffold the Next.js app**, install `@tanstack/react-query`, `next-themes`, `recharts`, init shadcn/ui (`button`, `card`, `badge`, `table`, `tabs`, `select`, `input`, `dialog`, `skeleton`, `sonner` toast components), implement `api-client.ts`, `types.ts`, layout/sidebar/theme files.
- [ ] **Step 4: Run test** — expect PASS. Also run `npm run build` in `frontend/` to confirm the scaffold compiles.
- [ ] **Step 5: Commit**

---

### Task 15: Overview dashboard + Discoveries feed pages

**Files:**
- Create: `frontend/src/app/page.tsx`, `frontend/src/app/discoveries/page.tsx`
- Create: `frontend/src/components/discoveries/discovery-card.tsx`, `discovery-filters.tsx`
- Create: `frontend/src/components/charts/activity-chart.tsx` (Recharts, fed by real `/api/dashboard/metrics`)
- Test: `frontend/tests/discoveries.test.tsx`, `frontend/tests/dashboard.test.tsx` (MSW-mocked API)

**Interfaces:**
- Consumes: `apiGet`, `DashboardMetrics`, `Discovery`/`DiscoveryListResponse` types (Task 14); `GET /api/dashboard/metrics`, `GET /api/discoveries` (Task 7).
- Produces: dashboard cards (total discoveries, missions by status, skill levels summary, latest briefing teaser) all sourced from the live query — no literal numbers in JSX. Discoveries feed: search box, category filter (covers GitHub trending/releases, HF models, arXiv papers, HN as filter values on the same list, satisfying those sidebar-adjacent spec items as filtered views rather than separate pages), sort (score/date), pagination controls, loading skeletons, and an explicit empty state ("No discoveries yet — run a refresh") with a manual "Refresh now" button wired to `POST /api/discoveries/refresh`.

- [ ] **Step 1: Write failing tests** — `dashboard.test.tsx::renders_real_metrics_from_api_not_hardcoded`, `discoveries.test.tsx::shows_empty_state_when_no_discoveries`, `::filters_by_category`, `::refresh_button_calls_refresh_endpoint_and_refetches`.
- [ ] **Step 2: Run** `npx vitest run` — expect FAIL.
- [ ] **Step 3: Implement** the two pages and components using React Query hooks against `apiGet`/`apiPost`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 16: Daily briefing page + Mission board + Mission detail pages

**Files:**
- Create: `frontend/src/app/briefing/page.tsx`, `frontend/src/app/missions/page.tsx`, `frontend/src/app/missions/[id]/page.tsx`
- Create: `frontend/src/components/missions/mission-board.tsx`, `mission-form.tsx`, `acceptance-criteria-list.tsx`
- Test: `frontend/tests/briefing.test.tsx`, `frontend/tests/missions.test.tsx`

**Interfaces:**
- Consumes: `GET/POST /api/briefings/*`, `GET/POST/PATCH /api/missions/*` (Tasks 9, 11).
- Produces: Briefing page showing all spec fields with source links + estimated learning time, "Generate today's briefing" button, and the one-mission CTA linking into mission creation. Mission board: 6-column status board (Inbox/Ready/In Progress/Blocked/Completed/Skipped) with drag-free status-change buttons (dropdown, not drag-and-drop, to keep scope realistic), "New mission" dialog (manual or from-discovery), priority/reschedule controls, time-spent input. Mission detail page: full mission content, acceptance-criteria checkboxes (`POST /api/missions/{id}/criteria/{cid}`), completion-notes field, status transition control, deadline shown in Asia/Karachi via a shared `formatKarachi` helper in `lib/format.ts`.

- [ ] **Step 1: Write failing tests** — `briefing.test.tsx::renders_briefing_sections_and_generate_button`, `missions.test.tsx::creates_mission_from_discovery`, `::updates_status_and_moves_board_column`, `::checking_all_acceptance_criteria_is_tracked_individually`, `::deadline_is_displayed_in_karachi_time`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** pages/components, `lib/format.ts::formatKarachi(isoUtc: string) -> string`.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 17: Skills/roadmap, Projects (portfolio), History, Settings pages

**Files:**
- Create: `frontend/src/app/skills/page.tsx`, `frontend/src/app/projects/page.tsx`, `frontend/src/app/history/page.tsx`, `frontend/src/app/settings/page.tsx`
- Create: `frontend/src/components/charts/skill-radar.tsx`
- Test: `frontend/tests/skills-settings.test.tsx`

**Interfaces:**
- Consumes: `GET /api/skills`, `GET /api/skills/roadmap`, `GET/POST /api/projects`, `GET /api/settings/scheduler-runs` + discovery/mission history endpoints, `GET/PUT /api/settings` (Tasks 10, 12).
- Produces: Skills page (level badges + Recharts radar/bar from real skill rows + 30/60/90-day roadmap text); Projects page (portfolio list, auto-populated from completed missions' `Project` records, manual add form); History page (timeline combining `SourceRun`, `SchedulerRun`, and completed/overdue missions — read-only, real data only); Settings page showing LLM configuration status (configured/not, never the raw key), schedule hour/minute editor, enabled-sources toggles, and — when no LLM key is configured — a visible instructional banner explaining how to enable LLM features via `.env`.

- [ ] **Step 1: Write failing tests** — `skills-settings.test.tsx::renders_real_skill_levels_not_mock_data`, `::settings_shows_llm_not_configured_banner_when_unset`, `::history_lists_real_source_and_scheduler_runs`.
- [ ] **Step 2: Run tests** — expect FAIL.
- [ ] **Step 3: Implement** the four pages and the radar chart component.
- [ ] **Step 4: Run tests** — expect PASS.
- [ ] **Step 5: Commit**

---

### Task 18: End-to-end workflow verification (manual, against running servers)

**Files:** none created; this is a verification-only task.

- [ ] **Step 1:** Start backend (`uvicorn app.main:app --reload`) and frontend (`npm run dev`) locally per `scripts/start-backend.ps1` / `start-frontend.ps1` (written in Task 19).
- [ ] **Step 2:** With no LLM key configured, click "Refresh now" on Discoveries and confirm real items appear (or a clear empty/error state if all sources are rate-limited at that moment — document which occurred).
- [ ] **Step 3:** Generate today's briefing from the UI and confirm it reflects persisted discoveries, not placeholder text.
- [ ] **Step 4:** Create a mission from a discovery, confirm the deadline shown is creation-time + 24h in Asia/Karachi.
- [ ] **Step 5:** Move the mission through statuses to Completed, confirm acceptance criteria, recap, and a new `Project`/skill-level change appear.
- [ ] **Step 6:** Restart both servers and confirm all data (discoveries, mission, skill level, project) persisted via the SQLite file.
- [ ] **Step 7:** Record in the final report exactly which of these 6 steps passed, with any caveats (e.g., a specific source being rate-limited unauthenticated).

---

### Task 19: Scripts, env templates, README

**Files:**
- Create: `scripts/start-backend.ps1`, `scripts/start-frontend.ps1`, `scripts/init-db.ps1`
- Create: `.env.example` (root, documents both backend and frontend vars in one place pointing to each app's own `.env.example`)
- Create: `README.md` (setup, running both apps, env config, DB init/migration commands, troubleshooting — including "no LLM key" behavior and the OS-scheduler note from Global Constraints)

- [ ] **Step 1:** Write the three PowerShell scripts (venv activation + `uvicorn` / `npm run dev` / `alembic upgrade head` respectively).
- [ ] **Step 2:** Write `.env.example` files (root, `backend/.env.example` already from Task 1, `frontend/.env.local.example` already from Task 14) — verify all three are present and consistent.
- [ ] **Step 3:** Write `README.md` covering the full setup/run/troubleshooting flow and explicitly stating the scheduler needs a running backend process or an OS-level scheduler as a substitute.
- [ ] **Step 4:** Dry-run each script (`pwsh -File scripts/start-backend.ps1` etc. with a short timeout) to confirm no syntax errors / path errors.
- [ ] **Step 5: Commit**

---

## Self-Review Notes

- **Spec coverage:** All 13 numbered product sections map to tasks: (1) collection → Tasks 5–7; (2) dashboard/UI → Tasks 14–17; (3) ranking → Task 4; (4) briefing → Task 11; (5) missions → Task 9; (6) skills/review → Task 10; (7) persistence/migrations → Task 2; (8) API design → Tasks 7/9/10/11/12; (9) scheduler/notifications → Task 12 (email/Telegram notification channels are explicitly optional per spec and are **not** included in this MVP plan — noted as a gap below, acceptable since spec says they "must not be required for the core product"); (10) LLM abstraction → Task 8; (11) security → Task 3's `url_safety`, untrusted-content handling woven into collectors (Task 5) and error handler (Task 1); (12) testing → Tasks 1–17's inline tests plus Task 13 gate; (13) project structure/delivery → Tasks 1, 14, 19.
- **Known scope gap (explicit, not accidental):** optional email/Telegram notifications are out of scope for this plan since the spec marks them optional and non-core; call this out explicitly in the final report rather than silently skipping it.
- **Type consistency check:** `Mission.status` enum values (`inbox/ready/in_progress/blocked/completed/skipped`) are identical across Task 2 (model), Task 9 (service/routes), Task 16 (frontend board columns). `ScoreResult`/`RawDiscovery`/`Discovery` field names are consistent from Task 4 → Task 5 → Task 7. `LLMProvider`'s three method names (`generate_briefing`/`generate_mission`/`generate_recap`) are identical across Task 8's protocol, `NullProvider`, `OpenAIProvider`, and the Task 9/11 call sites.
- **Review Focus coverage:** confirmed each of the 5 items has an owning task and named test(s) (see "Review Focus" section above) rather than being left implicit.
