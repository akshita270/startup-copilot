"""
Langfuse v3 tracing client — wraps LLM calls with traces and generations.
No-ops gracefully when LANGFUSE_PUBLIC_KEY is not set.
"""
from contextlib import nullcontext
from functools import lru_cache
import structlog

log = structlog.get_logger()


@lru_cache(maxsize=1)
def _get_client():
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
        log.info("langfuse.initialized")
        return client
    except Exception as e:
        log.warning("langfuse.init_failed", error=str(e))
        return None


def pipeline_span(run_id: str, domain: str, idea_name: str, user_id: str = ""):
    """Context manager for the top-level pipeline trace span."""
    client = _get_client()
    if not client:
        return nullcontext(None)
    try:
        return client.start_as_current_span(
            name="pipeline_run",
            metadata={
                "domain": domain,
                "idea": idea_name,
                "run_id": run_id,
                "user_id": user_id or "anonymous",
            },
        )
    except Exception as e:
        log.warning("langfuse.span_failed", error=str(e))
        return nullcontext(None)


def agent_generation(agent_name: str, model: str, system_prompt: str, user_prompt: str):
    """Context manager for a generation observation (one agent's LLM call)."""
    client = _get_client()
    if not client:
        return nullcontext(None)
    try:
        return client.start_as_current_observation(
            as_type="generation",
            name=agent_name,
            model=model,
            input={
                "system": system_prompt[:2000] if system_prompt else "",
                "user": user_prompt[:2000] if user_prompt else "",
            },
        )
    except Exception as e:
        log.warning("langfuse.generation_failed", error=str(e))
        return nullcontext(None)


def flush():
    client = _get_client()
    if client:
        try:
            client.flush()
        except Exception:
            pass
