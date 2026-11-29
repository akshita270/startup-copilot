from functools import lru_cache
from supabase import create_client, Client
from config import get_settings
from typing import Optional
import json
import structlog

log = structlog.get_logger()


@lru_cache(maxsize=1)
def get_supabase() -> Client:
    settings = get_settings()
    return create_client(settings.supabase_url, settings.supabase_service_key)


async def save_run(
    domain: str,
    selected_idea: dict,
    agent_outputs: dict,
    user_id: Optional[str] = None,
    status: str = "completed"
) -> Optional[dict]:
    try:
        client = get_supabase()
        data = {
            "domain": domain,
            "selected_idea": json.dumps(selected_idea),
            "agent_outputs": json.dumps(agent_outputs),
            "status": status,
            "is_public": False,
        }
        if user_id:
            data["user_id"] = user_id
        result = client.table("runs").insert(data).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        log.error("db.save_run_error", error=str(e))
        return None


async def update_run(run_id: str, updates: dict) -> Optional[dict]:
    try:
        client = get_supabase()
        serialized = {}
        for k, v in updates.items():
            serialized[k] = json.dumps(v) if isinstance(v, (dict, list)) else v
        result = client.table("runs").update(serialized).eq("id", run_id).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        log.error("db.update_run_error", run_id=run_id, error=str(e))
        return None


async def get_runs(limit: int = 20, user_id: Optional[str] = None) -> list:
    try:
        client = get_supabase()
        query = (
            client.table("runs")
            .select("id, domain, selected_idea, status, created_at, is_public")
            .order("created_at", desc=True)
            .limit(limit)
        )
        if user_id:
            query = query.eq("user_id", user_id)
        result = query.execute()
        rows = result.data or []
        for row in rows:
            if isinstance(row.get("selected_idea"), str):
                try:
                    row["selected_idea"] = json.loads(row["selected_idea"])
                except Exception:
                    pass
        return rows
    except Exception as e:
        log.error("db.get_runs_error", error=str(e))
        return []


async def save_agent_metric(
    agent_name: str,
    run_id: str,
    success: bool,
    latency_ms: int,
    error: Optional[str] = None,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    cost_usd: float = 0.0,
    retries: int = 0,
) -> None:
    try:
        client = get_supabase()
        client.table("agent_metrics").insert({
            "agent_name": agent_name,
            "run_id": run_id,
            "success": success,
            "latency_ms": latency_ms,
            "error": error,
            "prompt_tokens": prompt_tokens,
            "completion_tokens": completion_tokens,
            "cost_usd": cost_usd,
            "retries": retries,
        }).execute()
    except Exception as e:
        log.warning("db.save_metric_error", agent=agent_name, error=str(e))


async def get_agent_metrics() -> list:
    try:
        client = get_supabase()
        result = (
            client.table("agent_metrics")
            .select("*")
            .order("created_at", desc=True)
            .limit(500)
            .execute()
        )
        return result.data or []
    except Exception as e:
        log.error("db.get_metrics_error", error=str(e))
        return []


async def get_pipeline_run_count() -> int:
    try:
        client = get_supabase()
        result = client.table("runs").select("id", count="exact").execute()
        return result.count or 0
    except Exception as e:
        log.error("db.run_count_error", error=str(e))
        return 0


async def get_daily_request_counts() -> list:
    try:
        client = get_supabase()
        result = (
            client.table("agent_metrics")
            .select("created_at, agent_name")
            .order("created_at", desc=False)
            .limit(2000)
            .execute()
        )
        rows = result.data or []
        from collections import defaultdict
        daily: dict = defaultdict(int)
        for row in rows:
            day = row["created_at"][:10]
            daily[day] += 1
        return [{"date": d, "count": c} for d, c in sorted(daily.items())[-14:]]
    except Exception as e:
        log.error("db.daily_counts_error", error=str(e))
        return []


async def get_run_by_id(run_id: str) -> Optional[dict]:
    try:
        client = get_supabase()
        result = client.table("runs").select("*").eq("id", run_id).single().execute()
        row = result.data
        if row:
            for field in ("selected_idea", "agent_outputs"):
                if isinstance(row.get(field), str):
                    try:
                        row[field] = json.loads(row[field])
                    except Exception:
                        pass
        return row
    except Exception as e:
        log.error("db.get_run_error", run_id=run_id, error=str(e))
        return None


async def get_public_run(run_id: str) -> Optional[dict]:
    """Fetch a run only if it has been marked public — no auth required."""
    try:
        client = get_supabase()
        result = (
            client.table("runs")
            .select("*")
            .eq("id", run_id)
            .eq("is_public", True)
            .single()
            .execute()
        )
        row = result.data
        if row:
            for field in ("selected_idea", "agent_outputs"):
                if isinstance(row.get(field), str):
                    try:
                        row[field] = json.loads(row[field])
                    except Exception:
                        pass
        return row
    except Exception:
        return None


async def set_run_public(run_id: str, user_id: str, is_public: bool) -> Optional[dict]:
    """Toggle is_public on a run the user owns."""
    try:
        client = get_supabase()
        result = (
            client.table("runs")
            .update({"is_public": is_public})
            .eq("id", run_id)
            .eq("user_id", user_id)
            .execute()
        )
        return result.data[0] if result.data else None
    except Exception as e:
        log.error("db.set_public_error", run_id=run_id, error=str(e))
        return None


async def save_agent_feedback(
    run_id: str,
    agent_name: str,
    user_id: str,
    rating: int,  # 1 = thumbs up, -1 = thumbs down
) -> None:
    """Store human feedback on a single agent output."""
    try:
        client = get_supabase()
        client.table("agent_feedback").upsert({
            "run_id": run_id,
            "agent_name": agent_name,
            "user_id": user_id,
            "rating": rating,
        }, on_conflict="run_id,agent_name,user_id").execute()
    except Exception as e:
        log.warning("db.feedback_error", run_id=run_id, agent=agent_name, error=str(e))
