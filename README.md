# StartupAI — AI-Powered Startup Co-Pilot

Generate a complete startup blueprint in minutes using a 6-agent AI pipeline. Market research, competitor analysis, revenue model, MVP plan, synthesis, and an investor pitch deck — fully automated.

---

## Live Demo

**Frontend:** [Vercel deployment](https://startup-copilot.vercel.app) *(update with your URL)*  
**Backend:** Google Cloud Run — `asia-south1`

---

## Tech Stack

| Layer         | Technology                                      |
|---------------|-------------------------------------------------|
| Frontend      | React 18 + Vite, deployed on Vercel             |
| Backend       | FastAPI (Python 3.11), deployed on Google Cloud Run |
| Auth          | Supabase Auth (Google OAuth)                    |
| Database      | Supabase (PostgreSQL)                           |
| AI Pipeline   | LangGraph (multi-agent orchestration)           |
| LLM           | Groq API — `openai/gpt-oss-20b`                 |
| Realtime      | Redis pub/sub via Upstash (SSE streaming)       |
| Observability | Langfuse v3 (LLM tracing)                       |
| Slides        | python-pptx                                     |
| Rate Limiting | slowapi                                         |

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
│   ├── agents/                One file per AI agent (6 pipeline agents)
│   │   ├── market_agent.py    Market Research
│   │   ├── competitor_agent.py Competitor Analysis
│   │   ├── revenue_agent.py   Revenue Model
│   │   ├── mvp_agent.py       MVP Planner
│   │   ├── synthesis_agent.py Synthesis / Executive Summary
│   │   ├── pitch_agent.py     Pitch Deck Generator
│   │   └── idea_agent.py      Idea Generation (pre-pipeline)
│   ├── pipeline/
│   │   ├── graph.py           LangGraph DAG definition
│   │   ├── state.py           PipelineState TypedDict
│   │   └── worker.py          Async pipeline runner + Redis pub/sub
│   ├── utils/
│   │   ├── groq_client.py     LLM client with Langfuse generation tracing
│   │   ├── langfuse_client.py Langfuse v3 tracing helpers
│   │   └── json_parser.py     Robust JSON parser (7 fallback strategies)
│   ├── main.py                FastAPI routes + SSE streaming
│   ├── database.py            Supabase read/write helpers
│   ├── pptx_generator.py      python-pptx dark-theme slide builder
│   ├── config.py              pydantic-settings env loader
│   └── requirements.txt
│
├── supabase_schema.sql        Run once in Supabase SQL editor
└── README.md
```

---

## Pipeline Architecture

```
User submits domain
       │
       ▼
  Idea Generation  ──► User selects one idea
       │
       ▼
┌──────────────────────────────────┐
│          LangGraph DAG           │
│                                  │
│  Market Research ─┐              │
│                   ├─► Revenue ─► MVP ─► Synthesis ─► Pitch Deck
│  Competitor ──────┘              │
│                                  │
└──────────────────────────────────┘
       │
       ▼
  SSE stream via Redis pub/sub
  (real-time progress to frontend)
       │
       ▼
  Supabase persistence + PPTX export
```

Market Research and Competitor Analysis run in parallel. All subsequent agents are sequential.

---

## The 6 Pipeline Agents

| # | Agent              | Output |
|---|--------------------|--------|
| 1 | Market Research    | TAM/SAM/SOM, trends, customer persona, pain points |
| 2 | Competitor Analysis | 4–5 real competitors, gap analysis, positioning strategy |
| 3 | Revenue Model      | 2–3 monetisation strategies, projections, unit economics |
| 4 | MVP Planner        | Core features, tech stack, 12-week timeline, team roles |
| 5 | Synthesis          | Executive summary, one-pager brief, startup score, next steps |
| 6 | Pitch Generator    | 11-slide deck outline with key points + speaker notes |

After the pipeline, a **PPTX Generator** converts the pitch deck output into a downloadable `.pptx`.

Idea generation (pre-pipeline) is a separate agent that produces 4 startup concepts with name, tagline, problem, target user, and UVP for the user to choose from.

---

## Quick Start

### 1. Clone

```bash
git clone <your-repo>
cd startup-copilot
```

### 2. Supabase setup

1. Create a project at [supabase.com](https://supabase.com)
2. **SQL Editor** → paste and run `supabase_schema.sql`
3. Enable **Google OAuth** under Authentication → Providers
4. Copy your **Project URL**, **anon key**, and **service_role key** from Settings → API

### 3. Redis setup (Upstash)

1. Create a free Redis database at [upstash.com](https://upstash.com)
2. Copy the `REDIS_URL` (starts with `rediss://`)

### 4. Get API keys

- **Groq:** [console.groq.com](https://console.groq.com) — free tier is sufficient
- **Langfuse:** [cloud.langfuse.com](https://cloud.langfuse.com) — free tier (optional, for tracing)
- **Tavily:** [app.tavily.com](https://app.tavily.com) — used by Competitor Analysis for web search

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
REDIS_URL=rediss://...
FRONTEND_URL=http://localhost:5173
TAVILY_API_KEY=tvly-...

# Optional — Langfuse LLM observability
LANGFUSE_PUBLIC_KEY=pk-lf-...
LANGFUSE_SECRET_KEY=sk-lf-...
LANGFUSE_HOST=https://cloud.langfuse.com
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
3. Framework: Vite
4. Add environment variables in Vercel dashboard:
   - `VITE_API_URL` → your Cloud Run URL
   - `VITE_SUPABASE_URL`, `VITE_SUPABASE_ANON_KEY`
   - `VITE_ADMIN_EMAILS` → comma-separated admin email(s)

---

## API Endpoints

| Method | Endpoint                    | Description                              |
|--------|-----------------------------|------------------------------------------|
| POST   | `/api/generate-ideas`       | Generate 4 startup ideas for a domain    |
| POST   | `/api/run-pipeline`         | Start full pipeline (returns run_id)     |
| GET    | `/api/pipeline-stream/{id}` | SSE stream of pipeline progress          |
| POST   | `/api/regenerate`           | Re-run a single agent                    |
| GET    | `/api/generate-pptx/{id}`   | Generate & stream `.pptx` download       |
| GET    | `/api/runs`                 | List run history for authenticated user  |
| GET    | `/api/runs/{id}`            | Get single run with full agent outputs   |
| GET    | `/api/evals`                | Admin: aggregate agent metrics           |
| GET    | `/health`                   | Health check                             |

---

## Observability

Langfuse v3 is integrated for full LLM tracing:

- Each pipeline run creates a **top-level span** (`pipeline_run`) visible in [cloud.langfuse.com](https://cloud.langfuse.com)
- Each agent's LLM call is a **generation** nested under the pipeline span, with input/output/token counts
- Per-agent JSON validity **scores** are attached to the trace

Tracing is optional — the pipeline runs fine without Langfuse keys set.

---

## Admin Dashboard (`/evals`)

Protected by `VITE_ADMIN_EMAILS`. Shows aggregate metrics per agent:
- Success rate
- Average latency
- Total runs

---

📝 Read the full blog → https://akshitajain.hashnode.dev/how-i-built-a-7-agent-ai-pipeline-that-generates-a-startup-blueprint-in-minutes
