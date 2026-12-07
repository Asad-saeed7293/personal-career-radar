# Personal Career Radar & Learning Planner

A local-first career intelligence workspace for prioritizing real BI, data,
cloud, developer-tool, and AI developments against an editable career profile.
Save an original source as a practical learning task, track progress and
evidence, and retain the research history in SQLite. The frontend is Next.js;
the API is FastAPI.

## Requirements

- Windows PowerShell
- Python 3.14
- Node.js and npm

## First-time setup

From the repository root (`D:\AI News`), create and install the backend environment:

```powershell
py -3.14 -m venv backend\.venv
backend\.venv\Scripts\python.exe -m pip install -r backend\requirements.txt
Copy-Item backend\.env.example backend\.env
```

Install frontend dependencies and create its local environment file:

```powershell
Set-Location frontend
npm ci
Copy-Item .env.local.example .env.local
Set-Location ..
```

The backend uses the existing local SQLite file `backend\dev.db` by default,
CORS origin `http://localhost:3000`, and deterministic templates. The startup
scripts create missing env files from examples without overwriting existing
configuration.

Edit career interests, skill levels, priorities, and daily learning time in
**Settings**; the initial profile is a starting point, not a claim that every
listed skill is mastered. The **Today** page selects a small set of current,
career-relevant discoveries. **GitHub & Tools**, **BI & Data**,
**AI & Automation**, and **Blogs & Podcasts** are filtered views of the same
source-backed radar. **My Plan** turns a discovery into an editable, linked task
with practical steps, schedule, deadline, notes, and completion evidence.

Choose an AI provider in **Settings**. Gemini uses Google's documented
`generateContent` API and defaults to `gemini-3.8-flash`; set `GEMINI_API_KEY`
in `backend\.env`. Google's pricing page lists the model's standard tier as
free, subject to account eligibility, model availability, and quotas; the app
never enables billing. See [Google's pricing page](https://ai.google.dev/gemini-api/docs/pricing).
Ollama is optional: install/run Ollama yourself, install a model yourself, and
select its local endpoint/model in Settings. The application never downloads
Ollama models. OpenAI-compatible providers use `OPENAI_API_KEY`. API keys
remain in the backend `.env`; the settings API returns only whether a key is
configured, never the key itself. A provider health check reports connectivity
and selected-model status. Any missing or failed provider falls back to clearly
labelled deterministic templates. Never commit local `.env` files.

An optional `GITHUB_TOKEN` can increase GitHub API rate limits.

## Initialize the database

Apply the checked-in Alembic migrations:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\init-db.ps1
```

## Run the application

Open two PowerShell windows from the repository root and start each server:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start-backend.ps1
```

```powershell
powershell -ExecutionPolicy Bypass -File scripts\start-frontend.ps1
```

Open the app at <http://127.0.0.1:3000> (also available as
<http://localhost:3000>). The API health endpoint is
<http://127.0.0.1:8000/api/health>.

Equivalent direct commands (from their respective app directories):

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

```powershell
Set-Location frontend
npm run dev
```

## Daily refresh and scheduler

Use **Refresh now** on the radar to collect from Hacker News, arXiv, GitHub,
Hugging Face, official OpenAI and Google AI feeds, Power BI and Microsoft
Fabric updates, dbt and Azure engineering blogs, and Changelog and Talk Python
podcast feeds. Source status, last attempt, and errors are shown in the app.
External services can rate-limit or be temporarily unavailable; each source
run is recorded separately, and a failed source does not prevent other
collectors from saving actual results.

The backend scheduler defaults to 8:00 AM Asia/Karachi. It runs only while the
backend process is running; to refresh while the app is stopped, configure an
OS-level scheduled task to call the refresh endpoint or run an equivalent
scheduled job. Existing discoveries and missions are retained across refreshes.

## Tests and production build

```powershell
Set-Location backend
.\.venv\Scripts\python.exe -m pytest tests -q
Set-Location ..\frontend
npm test
npm run lint
npm run build
```

## Troubleshooting

- **Frontend cannot reach the API:** confirm the backend is running and
  `frontend\.env.local` points `NEXT_PUBLIC_API_BASE_URL` to
  `http://localhost:8000/api`; restart Next.js after changing the env file.
- **CORS errors:** ensure `CORS_ORIGINS` in `backend\.env` includes the exact
  frontend origin, including scheme and port.
- **No discoveries appear:** check source runs in History. Network access and
  unauthenticated API rate limits may affect live collection. Use refresh again
  after transient errors.
- **Database schema errors:** rerun `scripts\init-db.ps1` and inspect the
  Alembic output.
- **LLM features use templates:** configure `OPENAI_API_KEY` in
  `backend\.env` and restart the backend. The default provider configuration
  safely falls back to local templates if the key is absent or a request fails.

Optional email and Telegram notifications are outside this MVP. The app does
not execute downloaded repositories or generated code.
