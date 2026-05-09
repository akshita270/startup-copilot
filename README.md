# StartupAI — AI-Powered Startup Co-Pilot

Generate a complete startup blueprint in minutes using a 7-agent AI pipeline. Market research, competitor analysis, revenue model, MVP plan, and an investor pitch deck — fully automated.

---

## Tech Stack

| Layer      | Technology                        |
|------------|-----------------------------------|
| Frontend   | React 18 + Vite                   |
| Backend    | FastAPI (Python 3.11+)            |
| Database   | Supabase (PostgreSQL)             |
| AI/LLM     | Groq API — `llama-3.3-70b-versatile` |
| Slides     | python-pptx                       |
| Frontend host | Vercel                         |
| Backend host  | Render                         |

---

## Project Structure

```
startup-copilot/
├── frontend/                  React Vite app
│   ├── src/
│   │   ├── components/        Navbar, PipelineTracker, IdeaCard, AgentOutputCard
│   │   │   └── outputs/       6 agent output display components
│   │   ├── hooks/             usePipeline (SSE stream handler)
│   │   ├── lib/               api.js
│   │   └── pages/             HomePage, PipelinePage, ResultsPage, HistoryPage, RunDetailPage
│   ├── .env
│   └── package.json
│
├── backend/                   FastAPI app
│   ├── agents/                One file per AI agent (7 total)
│   ├── utils/                 groq_client.py
│   ├── main.py                All API routes + SSE streaming
│   ├── database.py            Supabase read/write helpers
│   ├── pptx_generator.py      python-pptx dark-theme slide builder
│   ├── config.py              pydantic-settings env loader
│   ├── requirements.txt
│   └── .env
│
├── supabase_schema.sql        Run once in Supabase SQL editor
└── README.md
```

---

## Quick Start

### 1. Clone & set up

```bash
git clone <your-repo>
cd startup-copilot
```

### 2. Supabase setup

1. Create a project at [supabase.com](https://supabase.com)
2. Go to **SQL Editor** → paste and run `supabase_schema.sql`
3. Copy your **Project URL** and **service_role key** from Settings → API

### 3. Get a Groq API key

Sign up at [console.groq.com](https://console.groq.com) — free tier is sufficient.

### 4. Backend setup

```bash
cd backend
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate
pip install -r requirements.txt

# Edit .env with your keys:
cp .env.example .env
```

**.env** (backend):
```
GROQ_API_KEY=gsk_...
SUPABASE_URL=https://xxxx.supabase.co
SUPABASE_SERVICE_KEY=eyJ...
FRONTEND_URL=http://localhost:5173
```

Start the backend:
```bash
uvicorn main:app --reload --port 8000
```

### 5. Frontend setup

```bash
cd frontend
npm install

# Edit .env:
cp .env.example .env
```

**.env** (frontend):
```
VITE_API_URL=http://localhost:8000
VITE_SUPABASE_URL=https://xxxx.supabase.co
VITE_SUPABASE_ANON_KEY=eyJ...
```

Start the frontend:
```bash
npm run dev
```

Open [http://localhost:5173](http://localhost:5173)

---

## The 7 AI Agents

| # | Agent              | Output |
|---|--------------------|--------|
| 1 | Idea Generation    | 4 startup concepts with name, tagline, problem, target user, UVP |
| 2 | Market Research    | TAM/SAM/SOM, trends, customer persona, pain points |
| 3 | Competitor Analysis | 4-5 real competitors, gap analysis, positioning strategy |
| 4 | Revenue Model      | 2-3 monetization strategies, projections, unit economics |
| 5 | MVP Planner        | Core features, tech stack, 12-week timeline, team roles |
| 6 | Synthesis          | Executive summary, one-pager brief, startup score, next steps |
| 7 | Pitch Generator    | 11-slide deck outline with key points + speaker notes |

After the pipeline, a **PPTX Generator** converts Slide 7's output into a downloadable `.pptx`.

---

## Deploying

### Backend → Render

1. Push to GitHub
2. New Web Service on [render.com](https://render.com)
3. Build command: `pip install -r requirements.txt`
4. Start command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
5. Add env vars in Render dashboard (same as `.env`)
6. Update `FRONTEND_URL` to your Vercel URL

### Frontend → Vercel

1. Import repo on [vercel.com](https://vercel.com)
2. Root directory: `frontend`
3. Build command: `npm run build`
4. Add env vars: `VITE_API_URL=https://your-render-service.onrender.com`
5. Update `vite.config.js` proxy target for production if needed

---

## API Endpoints

| Method | Endpoint                    | Description                        |
|--------|-----------------------------|------------------------------------|
| POST   | `/api/generate-ideas`       | Generate 4 startup ideas           |
| POST   | `/api/run-pipeline`         | Run full pipeline (SSE stream)     |
| POST   | `/api/regenerate`           | Re-run a single agent              |
| POST   | `/api/generate-pptx/{id}`   | Generate & download `.pptx`        |
| GET    | `/api/runs`                 | List run history                   |
| GET    | `/api/runs/{id}`            | Get single run with full outputs   |
| GET    | `/health`                   | Health check                       |

📝 Read the full blog → https://akshitajain.hashnode.dev/how-i-built-a-7-agent-ai-pipeline-that-generates-a-startup-blueprint-in-minutes


