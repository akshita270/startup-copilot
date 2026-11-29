import asyncio
import json
import uuid
from contextlib import asynccontextmanager
from typing import AsyncGenerator, Optional

import sentry_sdk
import structlog
from fastapi import BackgroundTasks, FastAPI, HTTPException, Depends, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel
from redis import asyncio as aioredis
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.errors import RateLimitExceeded
from slowapi.util import get_remote_address

import base64
import importlib as _importlib
_pyjwt = _importlib.import_module("jwt")


def _get_user_key(request: Request) -> str:
    """Rate-limit by authenticated user ID; fall back to IP if token is absent/invalid."""
    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        token = auth[7:]
        try:
            # Try JWKS first (RS256) — fast path: unverified decode just to extract sub
            unverified = _pyjwt.decode(token, options={"verify_signature": False})
            sub = unverified.get("sub")
            if sub:
                return f"user:{sub}"
        except Exception:
            pass
    return get_remote_address(request)

import os

from config import get_settings
from database import (
    save_run, get_runs, get_run_by_id, update_run,
    get_agent_metrics, get_pipeline_run_count, get_daily_request_counts,
    get_public_run, set_run_public,
)
from auth import get_current_user_id, verify_token
from utils.input_guard import sanitize_domain, sanitize_text
from agents.idea_agent import run_idea_agent
from agents.market_agent import run_market_agent
from agents.competitor_agent import run_competitor_agent
from agents.revenue_agent import run_revenue_agent
from agents.mvp_agent import run_mvp_agent
from agents.synthesis_agent import run_synthesis_agent
from agents.pitch_agent import run_pitch_agent
from pipeline.worker import run_pipeline_job
from pptx_generator import generate_presentation
from pdf_generator import generate_pdf

# ---------------------------------------------------------------------------
# Bootstrap
# ---------------------------------------------------------------------------

settings = get_settings()
log = structlog.get_logger()

structlog.configure(
    processors=[
        structlog.contextvars.merge_contextvars,
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.add_log_level,
        structlog.processors.JSONRenderer(),
    ]
)

if settings.sentry_dsn:
    sentry_sdk.init(dsn=settings.sentry_dsn, traces_sample_rate=0.1)

limiter = Limiter(key_func=_get_user_key)

_redis: Optional[aioredis.Redis] = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    global _redis
    _redis = aioredis.from_url(settings.redis_url, decode_responses=True)
    log.info("redis.connected", url=settings.redis_url)
    yield
    await _redis.aclose()
    log.info("redis.disconnected")


def get_redis() -> aioredis.Redis:
    if _redis is None:
        raise RuntimeError("Redis not initialized")
    return _redis


app = FastAPI(title="StartupAI API", version="2.0.0", lifespan=lifespan)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

_cors_origins = [settings.frontend_url]
if settings.debug:
    _cors_origins += [
        "http://localhost:5173",
        "http://localhost:5174",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:5174",
    ]

app.add_middleware(
    CORSMiddleware,
    allow_origins=_cors_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS", "PATCH"],
    allow_headers=["*"],
    expose_headers=["*"],
    max_age=600,
)


@app.middleware("http")
async def correlation_id_middleware(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id)
    response = await call_next(request)
    response.headers["X-Request-ID"] = request_id
    return response


# ---------------------------------------------------------------------------
# Request models
# ---------------------------------------------------------------------------

class IdeaRequest(BaseModel):
    domain: str

    @property
    def clean_domain(self) -> str:
        return self.domain.strip()[:200]


class PipelineRequest(BaseModel):
    domain: str
    selected_idea: dict
    run_id: Optional[str] = None


class RegenerateRequest(BaseModel):
    agent_name: str
    run_id: str
    context: dict


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------

@app.get("/")
async def root():
    return {"name": "StartupAI API", "version": "2.0.0", "docs": "/docs", "health": "/health"}


@app.get("/health")
async def health():
    redis_ok = False
    try:
        redis = get_redis()
        await redis.ping()
        redis_ok = True
    except Exception:
        pass
    return {
        "status": "ok" if redis_ok else "degraded",
        "version": "2.0.0",
        "redis": "ok" if redis_ok else "unavailable",
    }


# ---------------------------------------------------------------------------
# Step 1 — Generate ideas
# ---------------------------------------------------------------------------

@app.post("/api/generate-ideas")
@limiter.limit("10/minute")
async def generate_ideas(
    request: Request,
    req: IdeaRequest,
    user_id: str = Depends(get_current_user_id),
):
    if not req.clean_domain:
        raise HTTPException(status_code=400, detail="Domain cannot be empty")
    try:
        domain = sanitize_domain(req.clean_domain)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid input")
    try:
        ideas = await run_idea_agent(domain)
        log.info("ideas.generated", user_id=user_id, domain=domain)
        return {"ideas": ideas}
    except Exception as e:
        log.error("ideas.error", user_id=user_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate ideas. Please try again.")


# ---------------------------------------------------------------------------
# Step 2 — Start pipeline (enqueue job, return run_id immediately)
# ---------------------------------------------------------------------------

@app.post("/api/run-pipeline")
@limiter.limit("5/minute")
async def run_pipeline(
    request: Request,
    req: PipelineRequest,
    background_tasks: BackgroundTasks,
    user_id: str = Depends(get_current_user_id),
):
    if not req.domain.strip():
        raise HTTPException(status_code=400, detail="Domain cannot be empty")
    if not req.selected_idea:
        raise HTTPException(status_code=400, detail="No idea selected")
    try:
        req.domain = sanitize_domain(req.domain.strip())
        # Sanitize idea fields that flow into agent prompts
        for field in ("name", "tagline", "problem", "target_user", "uvp"):
            if field in req.selected_idea:
                req.selected_idea[field] = sanitize_text(str(req.selected_idea[field]))
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid input")

    # Per-user daily quota check
    if settings.daily_run_limit > 0:
        redis = get_redis()
        from datetime import date
        quota_key = f"pipeline:daily:{user_id}:{date.today().isoformat()}"
        daily_count = await redis.incr(quota_key)
        if daily_count == 1:
            await redis.expire(quota_key, 86400)  # TTL = 24 h
        if daily_count > settings.daily_run_limit:
            raise HTTPException(
                status_code=429,
                detail=f"Daily limit of {settings.daily_run_limit} runs reached. Try again tomorrow.",
            )

    run_id = req.run_id or str(uuid.uuid4())
    redis = get_redis()

    job = {
        "run_id": run_id,
        "domain": req.domain.strip(),
        "selected_idea": req.selected_idea,
        "user_id": user_id,
    }

    background_tasks.add_task(run_pipeline_job, job, redis)

    log.info("pipeline.started", run_id=run_id, user_id=user_id)
    return {"run_id": run_id, "status": "queued"}


# ---------------------------------------------------------------------------
# Step 3 — SSE stream: subscribe to Redis pubsub for a run
# ---------------------------------------------------------------------------

@app.get("/api/pipeline-stream/{run_id}")
async def stream_pipeline(
    run_id: str,
    user_id: str = Depends(get_current_user_id),
):
    # Ownership check: verify this run belongs to the requesting user.
    # We check the event store key — if the run is in progress it may not be
    # in the DB yet, so we also accept when the DB row is owned by this user
    # or has no user_id (legacy runs created before auth was added).
    run = await get_run_by_id(run_id)
    if run and run.get("user_id") and run["user_id"] != user_id:
        raise HTTPException(status_code=403, detail="Access denied")

    redis = get_redis()

    async def event_generator() -> AsyncGenerator[str, None]:
        store_key = f"pipeline:{run_id}:events"

        # Replay any events already stored (handles race where pipeline finishes first)
        stored = await redis.lrange(store_key, 0, -1)
        for raw in stored:
            data = json.loads(raw)
            event_name = data.pop("event", "message")
            yield f"event: {event_name}\ndata: {json.dumps(data)}\n\n"
            if event_name in ("pipeline_done", "pipeline_error"):
                return  # pipeline already finished, no need to subscribe

        # Subscribe for live events (pipeline still running)
        pubsub = redis.pubsub()
        await pubsub.subscribe(f"pipeline:{run_id}")
        log.info("sse.subscribed", run_id=run_id, user_id=user_id)

        try:
            async for message in pubsub.listen():
                if message["type"] != "message":
                    continue

                data = json.loads(message["data"])
                event_name = data.pop("event", "message")
                yield f"event: {event_name}\ndata: {json.dumps(data)}\n\n"

                if event_name in ("pipeline_done", "pipeline_error"):
                    break
        except asyncio.CancelledError:
            pass
        finally:
            await pubsub.unsubscribe(f"pipeline:{run_id}")
            log.info("sse.unsubscribed", run_id=run_id)

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


# ---------------------------------------------------------------------------
# Regenerate a single agent
# ---------------------------------------------------------------------------

AGENT_MAP = {
    "market_research": run_market_agent,
    "competitor": run_competitor_agent,
    "revenue_model": run_revenue_agent,
    "mvp_plan": run_mvp_agent,
    "synthesis": run_synthesis_agent,
    "pitch_deck": run_pitch_agent,
}


@app.post("/api/regenerate")
@limiter.limit("6/minute")
async def regenerate_agent(
    request: Request,
    req: RegenerateRequest,
    user_id: str = Depends(get_current_user_id),
):
    if req.agent_name not in AGENT_MAP:
        raise HTTPException(status_code=400, detail=f"Unknown agent: {req.agent_name}")

    try:
        output = await AGENT_MAP[req.agent_name](req.context)
        run = await get_run_by_id(req.run_id)
        if run:
            outputs = run.get("agent_outputs", {})
            outputs[req.agent_name] = output
            await update_run(req.run_id, {"agent_outputs": outputs})
        log.info("agent.regenerated", agent=req.agent_name, run_id=req.run_id)
        return {"agent": req.agent_name, "output": output}
    except Exception as e:
        log.error("agent.regenerate_error", agent=req.agent_name, error=str(e))
        raise HTTPException(status_code=500, detail="Regeneration failed. Please try again.")


# ---------------------------------------------------------------------------
# PPTX download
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
        log.error("pptx.error", run_id=run_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate presentation. Please try again.")


# ---------------------------------------------------------------------------
# PDF download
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

    outputs = run.get("agent_outputs", {})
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
        log.error("pdf.error", run_id=run_id, error=str(e))
        raise HTTPException(status_code=500, detail="Failed to generate PDF. Please try again.")


# ---------------------------------------------------------------------------
# Run history
# ---------------------------------------------------------------------------

def _require_admin(payload: dict = Depends(verify_token)) -> str:
    user_id: Optional[str] = payload.get("sub")
    email: str = payload.get("email", "")
    admin_set = {e.strip().lower() for e in settings.admin_emails.split(",") if e.strip()}
    if not admin_set or email.lower() not in admin_set:
        raise HTTPException(status_code=403, detail="Admin access required")
    return user_id or ""


@app.get("/api/metrics")
async def agent_metrics(
    user_id: str = Depends(_require_admin),
    recent_runs: int = 0,  # 0 = all time; N = last N pipeline runs
):
    """Aggregated agent eval metrics for the dashboard."""
    rows = await get_agent_metrics()

    # Filter to last N pipeline runs if requested
    if recent_runs > 0:
        # Collect unique run_ids in reverse-chronological order
        seen_runs: list = []
        seen_set: set = set()
        for row in rows:  # already ordered desc by created_at
            rid = row.get("run_id")
            if rid and rid not in seen_set:
                seen_runs.append(rid)
                seen_set.add(rid)
            if len(seen_runs) >= recent_runs:
                break
        allowed = set(seen_runs)
        rows = [r for r in rows if r.get("run_id") in allowed]

    # Aggregate per agent
    from collections import defaultdict
    agg = defaultdict(lambda: {
        "total": 0, "success": 0, "latency_sum": 0, "errors": [],
        "prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0, "retries": 0,
    })
    for row in rows:
        name = row["agent_name"]
        agg[name]["total"] += 1
        if row["success"]:
            agg[name]["success"] += 1
        agg[name]["latency_sum"] += row.get("latency_ms", 0)
        agg[name]["prompt_tokens"] += row.get("prompt_tokens") or 0
        agg[name]["completion_tokens"] += row.get("completion_tokens") or 0
        agg[name]["cost_usd"] += float(row.get("cost_usd") or 0)
        agg[name]["retries"] += row.get("retries") or 0
        if row.get("error"):
            agg[name]["errors"].append(row["error"])

    result = []
    for name, data in agg.items():
        total = data["total"]
        result.append({
            "agent": name,
            "total_runs": total,
            "success_rate": round(data["success"] / total * 100, 1) if total else 0,
            "avg_latency_ms": round(data["latency_sum"] / total) if total else 0,
            "error_count": total - data["success"],
            "recent_errors": data["errors"][-3:],
            "total_prompt_tokens": data["prompt_tokens"],
            "total_completion_tokens": data["completion_tokens"],
            "total_tokens": data["prompt_tokens"] + data["completion_tokens"],
            "total_cost_usd": round(data["cost_usd"], 4),
            "total_retries": data["retries"],
        })

    # Sort by known agent order
    order = ["market_research", "competitor", "revenue_model", "mvp_plan", "synthesis", "pitch_deck"]
    result.sort(key=lambda x: order.index(x["agent"]) if x["agent"] in order else 99)

    pipeline_runs, daily = await asyncio.gather(
        get_pipeline_run_count(),
        get_daily_request_counts(),
    )

    return {
        "metrics": result,
        "total_rows": len(rows),
        "pipeline_runs": pipeline_runs,
        "daily_requests": daily,
    }


@app.get("/api/runs")
async def list_runs(user_id: str = Depends(get_current_user_id)):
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
    if run.get("user_id") and run.get("user_id") != user_id:
        raise HTTPException(status_code=403, detail="Access denied")
    return run


# ---------------------------------------------------------------------------
# Public share endpoints (no auth required)
# ---------------------------------------------------------------------------

@app.get("/api/public/runs/{run_id}")
async def get_public_run_endpoint(run_id: str):
    """Return a run if the owner has made it public."""
    run = await get_public_run(run_id)
    if not run:
        raise HTTPException(status_code=404, detail="Run not found or not public")
    # Strip internal fields before returning
    run.pop("user_id", None)
    return run


# ---------------------------------------------------------------------------
# Visibility toggle (auth required — owner only)
# ---------------------------------------------------------------------------

class VisibilityRequest(BaseModel):
    is_public: bool


@app.patch("/api/runs/{run_id}/visibility")
async def toggle_visibility(
    run_id: str,
    body: VisibilityRequest,
    user_id: str = Depends(get_current_user_id),
):
    updated = await set_run_public(run_id, user_id, body.is_public)
    if not updated:
        raise HTTPException(status_code=404, detail="Run not found or access denied")
    share_url = f"{settings.frontend_url}/share/{run_id}" if body.is_public else None
    return {"run_id": run_id, "is_public": body.is_public, "share_url": share_url}
