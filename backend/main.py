import asyncio
import json
import uuid
from typing import AsyncGenerator, Optional

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from config import get_settings
from database import save_run, get_runs, get_run_by_id, update_run
from auth import get_current_user_id
from agents.idea_agent import run_idea_agent
from agents.market_agent import run_market_agent
from agents.competitor_agent import run_competitor_agent
from agents.revenue_agent import run_revenue_agent
from agents.mvp_agent import run_mvp_agent
from agents.synthesis_agent import run_synthesis_agent
from agents.pitch_agent import run_pitch_agent
from pptx_generator import generate_presentation
from pdf_generator import generate_pdf

settings = get_settings()

app = FastAPI(title="StartupAI API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Request / Response models
# ---------------------------------------------------------------------------

class IdeaRequest(BaseModel):
    domain: str


class PipelineRequest(BaseModel):
    domain: str
    selected_idea: dict
    run_id: Optional[str] = None


class RegenerateRequest(BaseModel):
    agent_name: str
    run_id: str
    context: dict


# ---------------------------------------------------------------------------
# Health check (public — no auth required)
# ---------------------------------------------------------------------------

@app.get("/health")
async def health():
    return {"status": "ok", "version": "1.0.0"}


# ---------------------------------------------------------------------------
# Step 1 — Generate ideas (quick, non-streaming)
# ---------------------------------------------------------------------------

@app.post("/api/generate-ideas")
async def generate_ideas(
    req: IdeaRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not req.domain.strip():
        raise HTTPException(status_code=400, detail="Domain cannot be empty")
    try:
        ideas = await run_idea_agent(req.domain.strip())
        return {"ideas": ideas}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Step 2 — Run full pipeline via Server-Sent Events
# ---------------------------------------------------------------------------

AGENT_SEQUENCE = [
    ("market_research",  "Market Research",       run_market_agent),
    ("competitor",       "Competitor Analysis",   run_competitor_agent),
    ("revenue_model",    "Revenue Model",         run_revenue_agent),
    ("mvp_plan",         "MVP Planner",           run_mvp_agent),
    ("synthesis",        "Synthesis",             run_synthesis_agent),
    ("pitch_deck",       "Pitch Generator",       run_pitch_agent),
]

# Inter-agent delay (seconds) to respect Groq free-tier rate limits
AGENT_DELAY = 2


async def pipeline_event_stream(
    domain: str, selected_idea: dict, run_id: str, user_id: str
) -> AsyncGenerator[str, None]:
    """
    Streams SSE events to the frontend:
      - agent_start   : {agent, label}
      - agent_done    : {agent, label, output}
      - agent_error   : {agent, label, error}
      - pipeline_done : {run_id}
    """

    def sse(event: str, data: dict) -> str:
        return f"event: {event}\ndata: {json.dumps(data)}\n\n"

    agent_outputs: dict = {}
    context: dict = {"domain": domain, "selected_idea": selected_idea}

    for key, label, agent_fn in AGENT_SEQUENCE:
        yield sse("agent_start", {"agent": key, "label": label})
        try:
            output = await agent_fn(context)
            agent_outputs[key] = output
            context[key] = output          # pass forward to next agents
            yield sse("agent_done", {"agent": key, "label": label, "output": output})
        except Exception as e:
            error_msg = str(e)
            agent_outputs[key] = {"error": error_msg}
            yield sse("agent_error", {"agent": key, "label": label, "error": error_msg})

        # Small delay between agents
        if key != AGENT_SEQUENCE[-1][0]:
            await asyncio.sleep(AGENT_DELAY)

    # Persist to database with user_id
    saved = await save_run(domain, selected_idea, agent_outputs, user_id=user_id)
    actual_run_id = saved["id"] if saved else run_id

    yield sse("pipeline_done", {"run_id": actual_run_id})


@app.post("/api/run-pipeline")
async def run_pipeline(
    req: PipelineRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not req.domain.strip():
        raise HTTPException(status_code=400, detail="Domain cannot be empty")
    if not req.selected_idea:
        raise HTTPException(status_code=400, detail="No idea selected")

    run_id = req.run_id or str(uuid.uuid4())

    return StreamingResponse(
        pipeline_event_stream(req.domain.strip(), req.selected_idea, run_id, user_id),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


# ---------------------------------------------------------------------------
# Regenerate a single agent
# ---------------------------------------------------------------------------

@app.post("/api/regenerate")
async def regenerate_agent(
    req: RegenerateRequest,
    user_id: str = Depends(get_current_user_id),
):
    agent_map = {
        "market_research": run_market_agent,
        "competitor":      run_competitor_agent,
        "revenue_model":   run_revenue_agent,
        "mvp_plan":        run_mvp_agent,
        "synthesis":       run_synthesis_agent,
        "pitch_deck":      run_pitch_agent,
    }
    if req.agent_name not in agent_map:
        raise HTTPException(status_code=400, detail=f"Unknown agent: {req.agent_name}")

    try:
        output = await agent_map[req.agent_name](req.context)
        # Persist updated output
        run = await get_run_by_id(req.run_id)
        if run:
            outputs = run.get("agent_outputs", {})
            outputs[req.agent_name] = output
            await update_run(req.run_id, {"agent_outputs": outputs})
        return {"agent": req.agent_name, "output": output}
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Generate & download PPTX
# ---------------------------------------------------------------------------

@app.post("/api/generate-pptx/{run_id}")
async def generate_pptx(
    run_id: str,
    user_id: str = Depends(get_current_user_id),
):
    run = await get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.get("user_id") and run.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    outputs = run.get("agent_outputs", {})
    pitch = outputs.get("pitch_deck")
    synthesis = outputs.get("synthesis")
    if not pitch:
        raise HTTPException(status_code=400, detail="Pitch deck output not found")

    try:
        file_path = await generate_presentation(
            pitch_data=pitch,
            synthesis_data=synthesis,
            run_id=run_id,
        )
        return FileResponse(
            path=file_path,
            filename=f"startup_pitch_{run_id[:8]}.pptx",
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Generate & download PDF
# ---------------------------------------------------------------------------

@app.post("/api/generate-pdf/{run_id}")
async def generate_pdf_endpoint(
    run_id: str,
    user_id: str = Depends(get_current_user_id),
):
    run = await get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    if run.get("user_id") and run.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    outputs      = run.get("agent_outputs", {})
    selected_idea = run.get("selected_idea", {})

    if not outputs:
        raise HTTPException(status_code=400, detail="No agent outputs found for this run")

    try:
        file_path = await generate_pdf(
            agent_outputs=outputs,
            selected_idea=selected_idea,
            run_id=run_id,
        )
        startup_name = selected_idea.get("name", "startup").replace(" ", "_").lower()
        return FileResponse(
            path=file_path,
            filename=f"{startup_name}_brief_{run_id[:8]}.pdf",
            media_type="application/pdf",
        )
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


# ---------------------------------------------------------------------------
# Run history
# ---------------------------------------------------------------------------

@app.get("/api/runs")
async def list_runs(
    user_id: str = Depends(get_current_user_id),
):
    runs = await get_runs(limit=20, user_id=user_id)
    return {"runs": runs}


@app.get("/api/runs/{run_id}")
async def get_run(
    run_id: str,
    user_id: str = Depends(get_current_user_id),
):
    run = await get_run_by_id(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found")
    # Ownership check — only enforce if run has a user_id set
    if run.get("user_id") and run.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return run
