# StartupAI

**Type a business domain, get a full startup blueprint in under 60 seconds.** A 6-agent LangGraph pipeline does the market research, competitor analysis, revenue model, MVP plan and an 11-slide pitch deck.

[![Live demo](https://img.shields.io/badge/Live_demo-startup--copilot--eight.vercel.app-000000?style=for-the-badge&logo=vercel)](https://startup-copilot-eight.vercel.app)
![Python](https://img.shields.io/badge/Python-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![LangGraph](https://img.shields.io/badge/LangGraph-1C3C3C?style=flat-square)
![React](https://img.shields.io/badge/React-20232A?style=flat-square&logo=react&logoColor=61DAFB)
![Google Cloud Run](https://img.shields.io/badge/Cloud_Run-4285F4?style=flat-square&logo=googlecloud&logoColor=white)

**Jump to:** [Quick start](#quick-start) · [Architecture](#pipeline-architecture) · [The 6 agents](#the-6-pipeline-agents) · [Roadmap](#roadmap)

<!-- DEMO GIF: record a 20-30 second screen capture (pick a domain, choose an idea, watch the agents run, open the results),
     save it as docs/demo.gif, then replace this comment with:
     ![StartupAI demo](docs/demo.gif) -->

## Key features

- **6 specialised agents:** Market Research and Competitor Analysis run in parallel, then Revenue Model, MVP Planner, Synthesis and Pitch Deck run in order, each building on the shared state.
- **Real data, not guesses:** agents call tools (Tavily web search, Wikipedia and a unit-economics calculator) to pull real market and competitor data.
- **Live progress:** every agent streams its status to the browser over SSE, backed by Redis pub/sub, with reconnect and replay.
- **Ready-to-use output:** TAM/SAM/SOM, competitor gap analysis, revenue model, 12-week MVP plan, a startup score, and a pitch deck you can export as PDF or PPTX.
- **Reliable by design:** retries, model fallback (Groq), rate-limit backoff and Pydantic validation on every agent output.
- **Observable and safe:** Langfuse tracing, an admin evals dashboard, prompt-injection input guard and per-user rate limits.
- **Deployed for real:** FastAPI on Google Cloud Run, React + Vite on Vercel, Supabase for Google login and storage. Backend health: [`/health`](https://startupai-backend-141030346502.asia-south1.run.app/health).

## Tech Stack

| Layer          | Technology                                                   |
|----------------|--------------------------------------------------------------|
| Frontend       | React 18 + Vite, deployed on Vercel                          |
| Backend        | FastAPI (Python 3.11), deployed on Google Cloud Run          |
| Auth           | Supabase Auth (Google OAuth)                                 |
| Database       | Supabase (PostgreSQL)                                        |
| AI Pipeline    | LangGraph (multi-agent orchestration)                        |
| LLM            | Groq API — `openai/gpt-oss-20b` + `llama-3.3-70b-versatile` fallback |
| Web Search     | Tavily API (Competitor & Market Research agents)             |
| Realtime       | Redis pub/sub via Upstash (SSE streaming)                    |
| Observability  | Langfuse v3 (LLM tracing) + custom Evals dashboard          |
| PDF Export     | ReportLab                                                    |
| Slides Export  | python-pptx                                                  |
| Rate Limiting  | slowapi (per-user JWT-based, daily quota)                    |
| Error Tracking | Sentry SDK                                                   |
| Containers     | Docker (Dockerfile included)                                 |

---

## Pipeline Architecture

```
User submits domain
       │
       ▼
  Idea Generation  ──► User selects one idea
       │
       ▼
┌──────────────────────────────────────────┐
│              LangGraph DAG               │
│                                          │
│  Market Research ─┐                      │
│                   ├─► Revenue ─► MVP ─► Synthesis ─► Pitch Deck
│  Competitor ──────┘                      │
│                                          │
└──────────────────────────────────────────┘
       │
       ▼
  SSE stream via Redis pub/sub
  (real-time progress to frontend)
       │
       ▼
  Supabase persistence + PDF / PPTX export
```

Market Research and Competitor Analysis run **in parallel**. All subsequent agents are sequential, each consuming the accumulated shared state from upstream agents.

---

## The 6 Pipeline Agents

| # | Agent               | Tools Used          | Output |
|---|---------------------|---------------------|--------|
| 1 | Market Research     | Tavily + Wikipedia  | TAM/SAM/SOM, trends, customer persona, pain points |
| 2 | Competitor Analysis | Tavily              | 4–5 real competitors, gap analysis, positioning strategy |
| 3 | Revenue Model       | Unit economics calc | 2–3 monetisation strategies, projections, unit economics |
| 4 | MVP Planner         | —                   | Core features, tech stack, 12-week timeline, team roles |
| 5 | Synthesis           | —                   | Executive summary, one-pager brief, startup score, next steps |
| 6 | Pitch Generator     | —                   | 11-slide deck outline with key points + speaker notes |

**Idea generation** (pre-pipeline) is a separate agent that produces 4 startup concepts for the user to choose from.

After the pipeline, PDF and PPTX generators convert agent outputs into downloadable files.

---

## Project Structure

```
startup-copilot/
├── frontend/
│   ├── src/
│   │   ├── components/        Navbar, PipelineTracker, IdeaCard, AgentOutputCard
│   │   │   └── outputs/       6 agent output display components
│   │   ├── contexts/          AuthContext (Supabase session)
│   │   ├── hooks/             usePipeline (SSE stream handler)
│   │   ├── lib/               api.js
│   │   └── pages/             HomePage, PipelinePage, ResultsPage, HistoryPage, EvalsPage
│   ├── .env.example
│   └── package.json
│
├── backend/
│   ├── agents/                One file per AI agent
│   │   ├── idea_agent.py      Idea Generation (pre-pipeline)
│   │   ├── market_agent.py    Market Research
│   │   ├── competitor_agent.py Competitor Analysis
│   │   ├── revenue_agent.py   Revenue Model
│   │   ├── mvp_agent.py       MVP Planner
│   │   ├── synthesis_agent.py Synthesis / Executive Summary
│   │   ├── pitch_agent.py     Pitch Deck Generator
│   │   ├── schemas.py         Pydantic output schemas
│   │   └── tools.py           Tavily search, Wikipedia, unit economics calculator
│   ├── pipeline/
│   │   ├── graph.py           LangGraph DAG definition
│   │   ├── state.py           PipelineState TypedDict
│   │   └── worker.py          Async pipeline runner + Redis pub/sub
│   ├── utils/
│   │   ├── groq_client.py     LLM client — retries, rate limit backoff, model fallback, token tracking
│   │   ├── input_guard.py     Prompt injection sanitization
│   │   ├── langfuse_client.py Langfuse v3 tracing helpers
│   │   └── json_parser.py     Robust JSON parser (7 fallback strategies)
│   ├── main.py                FastAPI routes + SSE streaming
│   ├── database.py            Supabase read/write helpers
│   ├── pdf_generator.py       ReportLab PDF brief builder
│   ├── pptx_generator.py      python-pptx dark-theme slide builder
│   ├── config.py              pydantic-settings env loader
│   └── requirements.txt
│
├── supabase_schema.sql        Run once in Supabase SQL editor
└── README.md
```

---

## Quick Start

### 1. Clone

```bash
git clone https://github.com/Akshita270/startup-copilot.git
cd startup-copilot
```

### 2. Supabase setup

1. Create a project at [supabase.com](https://supabase.com)
2. **SQL Editor** → paste and run `supabase_schema.sql`
3. Enable **Google OAuth** under Authentication → Providers
4. Set **Site URL** to your production frontend URL (e.g. `https://your-app.vercel.app`)
5. Add `https://your-app.vercel.app/**` to **Redirect URLs**
6. Copy your **Project URL**, **anon key**, and **service_role key** from Settings → API

### 3. Redis setup (Upstash)

1. Create a free Redis database at [upstash.com](https://upstash.com)
2. Copy the `REDIS_URL` (starts with `rediss://`)

### 4. Get API keys

- **Groq:** [console.groq.com](https://console.groq.com) — free tier is sufficient
- **Tavily:** [app.tavily.com](https://app.tavily.com) — used for real web search
- **Langfuse:** [cloud.langfuse.com](https://cloud.langfuse.com) — optional, for LLM tracing

### 5. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Fill in .env with your keys
```

**.env** (backend):
```env
GROQ_API_KEY=gsk_...
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJ...
SUPABASE_JWT_SECRET=your-jwt-secret
REDIS_URL=rediss://...
FRONTEND_URL=http://localhost:5173
TAVILY_API_KEY=tvly-...

# Optional — Langfuse LLM observability
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com

# Optional — Sentry error tracking
SENTRY_DSN=https://...

# Admin access (comma-separated emails)
ADMIN_EMAILS=you@example.com

# Set true for local dev (enables localhost CORS origins)
DEBUG=true

# Max pipeline runs per user per day (0 = unlimited)
DAILY_RUN_LIMIT=10
```

```bash
uvicorn main:app --reload --port 8000
```

### 6. Frontend setup

```bash
cd frontend
npm install

cp .env.example .env
# Fill in .env
```

**.env** (frontend):
```env
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://xxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
VITE_ADMIN_EMAILS=your@email.com
```

```bash
npm run dev
```

---

## Deploying

### Backend → Google Cloud Run

```bash
cd backend
gcloud run deploy startupai-backend \
  --source . \
  --region asia-south1 \
  --allow-unauthenticated \
  --port 8000 \
  --min-instances 1
```

Add all env vars via Cloud Run console or:
```bash
gcloud run services update startupai-backend \
  --update-env-vars KEY=value,KEY2=value2 \
  --region asia-south1
```

Set `--min-instances 1` to keep one warm instance and avoid cold-start race conditions with SSE streaming.

### Frontend → Vercel

1. Import repo at [vercel.com](https://vercel.com)
2. Root directory: `frontend`
3. Framework: **Vite**
4. Add environment variables in Vercel dashboard:
   - `VITE_API_URL` → your Cloud Run URL
   - `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
   - `VITE_ADMIN_EMAILS` → comma-separated admin email(s)

---

## API Endpoints

| Method | Endpoint                    | Description                             |
|--------|-----------------------------|-----------------------------------------|
| POST   | `/api/generate-ideas`       | Generate 4 startup ideas for a domain  |
| POST   | `/api/run-pipeline`         | Start full pipeline (returns run_id)   |
| GET    | `/api/pipeline-stream/{id}` | SSE stream of pipeline progress        |
| POST   | `/api/regenerate`           | Re-run a single agent                  |
| POST   | `/api/generate-pptx/{id}`  | Generate & stream `.pptx` download     |
| POST   | `/api/generate-pdf/{id}`   | Generate & stream PDF brief            |
| GET    | `/api/runs`                 | List run history for authenticated user|
| GET    | `/api/runs/{id}`            | Get single run with full agent outputs |
| GET    | `/api/metrics?recent_runs=N`| Admin: aggregate agent metrics (0=all time, N=last N pipeline runs) |
| GET    | `/health`                   | Health check                           |

---

## Reliability Engineering

Every pipeline agent has:

- **Retry loop** — 2 attempts at the agent level, 3 attempts inside the LLM client
- **Model fallback** — auto-switches to `llama-3.3-70b-versatile` on Groq 500/503 errors or empty responses with `finish_reason=length`
- **Rate limit backoff** — exponential `min(30 × 2ⁿ, 120)` seconds with `Retry-After` header support
- **Empty response guard** — raises immediately if Groq returns blank content, triggering fallback
- **max_tokens=8192** — avoids truncated JSON on large outputs
- **Pydantic validation** — every agent output validated against a typed schema before returning

Input sanitization (`input_guard.py`) strips prompt injection attempts and control characters at the API boundary before they reach any LLM.

---

## Observability

### Langfuse (LLM-level traces)
- Each pipeline run creates a top-level span (`pipeline_run`) in [cloud.langfuse.com](https://cloud.langfuse.com)
- Each LLM call is a nested **generation** with input/output/token counts
- Per-agent JSON validity **scores** are attached to the trace
- Tracing is optional — the pipeline runs without Langfuse keys set

### Evals Dashboard (`/evals`)
Admin-only. Tracks across every pipeline run:

| Metric | Description |
|--------|-------------|
| Success rate | % of runs where agent returned valid output |
| Failure rate | % of runs with errors |
| Avg latency | Mean response time per agent |
| Total tokens | Prompt + completion tokens consumed |
| Cost (USD) | Estimated LLM cost per agent at Groq rates |
| Retries | Number of retry attempts triggered |

Filter by **All time / Last 10 / Last 5 / Last 1** pipeline run(s) to isolate recent performance from historical data.

---

## Production Features

| Feature | Detail |
|---------|--------|
| Rate limiting | Per-user via JWT `sub` (not IP), 10 runs/min ideas, 5/min pipeline |
| Daily quota | Configurable `DAILY_RUN_LIMIT` per user via Redis counter |
| SSE reconnect | Exponential backoff (1s→2s→4s, 3 retries) + replays from Redis event store |
| Pipeline timeout | 5-minute hard cap via `asyncio.timeout` |
| Prompt injection guard | Regex + length sanitization on all user inputs before LLM calls |
| Admin guard | Backend-enforced (not just frontend) via JWT email check |
| Structured logs | structlog throughout, Sentry for exceptions |
| Supabase client | Singleton via `@lru_cache` |

---

## Roadmap

Shipped:

- [x] 6-agent pipeline with parallel research steps
- [x] Live SSE progress with reconnect and replay
- [x] PDF and PPTX export
- [x] Langfuse tracing and an admin evals dashboard
- [x] Re-run a single agent without restarting the whole pipeline

Next (suggested, not yet started):

- [ ] Automated tests for agent output schemas and the pipeline graph
- [ ] Judge the content quality of agent outputs (the evals dashboard today tracks success rate, latency, tokens and cost)

---

📝 Blog post: [How I Built a 6-Agent AI Pipeline That Generates a Startup Blueprint in Minutes](https://akshitajain.hashnode.dev/how-i-built-a-7-agent-ai-pipeline-that-generates-a-startup-blueprint-in-minutes)
