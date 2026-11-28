"""
Langfuse tracing client — wraps LLM calls with traces, spans and scores.
No-ops gracefully when LANGFUSE_PUBLIC_KEY is not set.
"""
from functools import lru_cache
from typing import Optional
import structlog

log = structlog.get_logger()

_enabled = False
_langfuse = None
_active_traces: dict = {}  # run_id -> trace object


@lru_cache(maxsize=1)
def _get_client():
    global _enabled, _langfuse
    try:
        from config import get_settings
        settings = get_settings()
        if not settings.langfuse_public_key or not settings.langfuse_secret_key:
            return None
        from langfuse import Langfuse
        client = Langfuse(
            public_key=settings.langfuse_public_key,
            secret_key=settings.langfuse_secret_key,
            host=settings.langfuse_host,
        )
        _enabled = True
        log.info("langfuse.initialized")
        return client
    except Exception as e:
        log.warning("langfuse.init_failed", error=str(e))
        return None


def create_trace(run_id: str, domain: str, idea_name: str, user_id: str = ""):
    client = _get_client()
    if not client:
        return None
    try:
        trace = client.trace(
            id=run_id,
            name="pipeline_run",
            metadata={"domain": domain, "idea": idea_name},
            user_id=user_id or "anonymous",
            tags=["pipeline"],
        )
        _active_traces[run_id] = trace
        return trace
    except Exception as e:
        log.warning("langfuse.trace_failed", error=str(e))
        return None


def get_trace(run_id: str):
    return _active_traces.get(run_id)


def create_generation(
    trace,
    agent_name: str,
    system_prompt: str,
    user_prompt: str,
    model: str,
):
    if not trace:
        return None
    try:
        return trace.generation(
            name=agent_name,
            model=model,
            input={"system": system_prompt, "user": user_prompt},
        )
    except Exception as e:
        log.warning("langfuse.generation_failed", error=str(e))
        return None


def end_generation(generation, output: str, usage: dict = None):
    if not generation:
        return
    try:
        generation.end(output=output, usage=usage)
    except Exception as e:
        log.warning("langfuse.end_generation_failed", error=str(e))


def score_output(trace, generation, agent_name: str, output: str, success: bool):
    """Score agent output: 1.0 if valid JSON produced, 0.0 if failed."""
    if not trace:
        return
    try:
        client = _get_client()
        if not client:
            return
        client.score(
            trace_id=trace.id,
            observation_id=generation.id if generation else None,
            name=f"{agent_name}_json_valid",
            value=1.0 if success else 0.0,
            comment="JSON parsed successfully" if success else "JSON parse failed",
        )
    except Exception as e:
        log.warning("langfuse.score_failed", error=str(e))


def flush():
    client = _get_client()
    if client:
        try:
            client.flush()
        except Exception:
            pass
