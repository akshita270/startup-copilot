from supabase import create_client, Client
from config import get_settings
from typing import Optional, Any
import json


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
    """Save a pipeline run to Supabase, tied to a specific user."""
    try:
        client = get_supabase()
        data = {
            "domain": domain,
            "selected_idea": json.dumps(selected_idea),
            "agent_outputs": json.dumps(agent_outputs),
            "status": status,
        }
        if user_id:
            data["user_id"] = user_id
        result = client.table("runs").insert(data).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        print(f"[DB] Error saving run: {e}")
        return None


async def update_run(run_id: str, updates: dict) -> Optional[dict]:
    """Update an existing run record."""
    try:
        client = get_supabase()
        # Serialize nested dicts to JSON strings
        serialized = {}
        for k, v in updates.items():
            serialized[k] = json.dumps(v) if isinstance(v, (dict, list)) else v
        result = client.table("runs").update(serialized).eq("id", run_id).execute()
        return result.data[0] if result.data else None
    except Exception as e:
        print(f"[DB] Error updating run: {e}")
        return None


async def get_runs(limit: int = 20, user_id: Optional[str] = None) -> list:
    """Fetch recent runs from Supabase, optionally filtered by user."""
    try:
        client = get_supabase()
        query = (
            client.table("runs")
            .select("id, domain, selected_idea, status, created_at")
            .order("created_at", desc=True)
            .limit(limit)
        )
        if user_id:
            query = query.eq("user_id", user_id)
        result = query.execute()
        rows = result.data or []
        # Parse JSON strings back to dicts
        for row in rows:
            if isinstance(row.get("selected_idea"), str):
                try:
                    row["selected_idea"] = json.loads(row["selected_idea"])
                except Exception:
                    pass
        return rows
    except Exception as e:
        print(f"[DB] Error fetching runs: {e}")
        return []


async def save_agent_metric(
    agent_name: str,
    run_id: str,
    success: bool,
    latency_ms: int,
    error: Optional[str] = None,
) -> None:
    """Store per-agent eval metric for the dashboard."""
    try:
        client = get_supabase()
        client.table("agent_metrics").insert({
            "agent_name": agent_name,
            "run_id": run_id,
            "success": success,
            "latency_ms": latency_ms,
            "error": error,
        }).execute()
    except Exception as e:
        print(f"[DB] Error saving metric: {e}")


async def get_agent_metrics() -> list:
    """Fetch aggregated per-agent metrics for the eval dashboard."""
    try:
        client = get_supabase()
        result = client.table("agent_metrics").select("*").order("created_at", desc=True).limit(500).execute()
        return result.data or []
    except Exception as e:
        print(f"[DB] Error fetching metrics: {e}")
        return []


async def get_pipeline_run_count() -> int:
    """Total pipeline runs from the runs table."""
    try:
        client = get_supabase()
        result = client.table("runs").select("id", count="exact").execute()
        return result.count or 0
    except Exception as e:
        print(f"[DB] Error fetching run count: {e}")
        return 0


async def get_daily_request_counts() -> list:
    """Requests per day for last 14 days (from agent_metrics, 1 row per pipeline per agent)."""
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
            day = row["created_at"][:10]  # YYYY-MM-DD
            daily[day] += 1
        return [{"date": d, "count": c} for d, c in sorted(daily.items())[-14:]]
    except Exception as e:
        print(f"[DB] Error fetching daily counts: {e}")
        return []


async def get_run_by_id(run_id: str) -> Optional[dict]:
    """Fetch a single run with full agent outputs."""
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
        print(f"[DB] Error fetching run {run_id}: {e}")
        return None
