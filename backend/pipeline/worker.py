"""
Pipeline worker: runs the LangGraph graph and publishes progress to Redis pubsub.

Flow per job:
  1. Receives job dict {run_id, domain, selected_idea, user_id}
  2. Streams LangGraph node updates via graph.astream()
  3. Publishes SSE-shaped events to Redis channel "pipeline:{run_id}"
  4. Saves final outputs to Supabase
  5. Publishes pipeline_done event
"""
import json
import asyncio
import time
import structlog

from pipeline.graph import pipeline_graph
from pipeline.state import initial_state
from database import save_run, save_agent_metric

log = structlog.get_logger()

AGENT_LABELS = {
    "market_research": "Market Research",
    "competitor": "Competitor Analysis",
    "revenue_model": "Revenue Model",
    "mvp_plan": "MVP Planner",
    "synthesis": "Synthesis",
    "pitch_deck": "Pitch Generator",
}


async def run_pipeline_job(job: dict, redis) -> None:
    run_id = job["run_id"]
    domain = job["domain"]
    selected_idea = job["selected_idea"]
    user_id = job["user_id"]
    channel = f"pipeline:{run_id}"
    store_key = f"pipeline:{run_id}:events"
    pipeline_start = time.monotonic()
    actual_run_id = run_id

    from utils.langfuse_client import pipeline_span, flush

    async def publish(event: str, data: dict):
        payload = json.dumps({"event": event, **data})
        await redis.rpush(store_key, payload)
        await redis.expire(store_key, 600)
        await redis.publish(channel, payload)

    state = initial_state(
        domain=domain,
        selected_idea=selected_idea,
        run_id=run_id,
        user_id=user_id,
    )

    agent_outputs: dict = {}
    completed: set = set()
    agent_timings: dict = {}

    await publish("agent_start", {"agent": "market_research", "label": AGENT_LABELS["market_research"]})
    await publish("agent_start", {"agent": "competitor", "label": AGENT_LABELS["competitor"]})
    agent_timings["market_research"] = time.monotonic()
    agent_timings["competitor"] = time.monotonic()

    PIPELINE_TIMEOUT = 300  # 5 minutes hard cap

    with pipeline_span(run_id, domain, selected_idea.get("name", ""), user_id) as lf_span:
        try:
            async with asyncio.timeout(PIPELINE_TIMEOUT):
                async for update in pipeline_graph.astream(state, stream_mode="updates"):
                    for node_name, node_output in update.items():
                        label = AGENT_LABELS.get(node_name, node_name)

                        if node_name == "errors" or not isinstance(node_output, dict):
                            continue

                        agent_data = node_output.get(node_name, {})
                        errors_list = node_output.get("errors", [])
                        latency_ms = int((time.monotonic() - agent_timings.get(node_name, pipeline_start)) * 1000)
                        success = bool(agent_data)
                        error_msg = None
                        if not success and errors_list:
                            agent_errors = [e for e in errors_list if e.startswith(node_name)]
                            error_msg = (agent_errors[-1] if agent_errors else errors_list[-1])[:500]

                        # Extract and strip token/retry metadata before publishing
                        meta = agent_data.pop("_meta", {}) if isinstance(agent_data, dict) else {}

                        await publish("agent_done", {
                            "agent": node_name,
                            "label": label,
                            "output": agent_data,
                        })
                        agent_outputs[node_name] = agent_data
                        completed.add(node_name)

                        asyncio.create_task(save_agent_metric(
                            agent_name=node_name,
                            run_id=run_id,
                            success=success,
                            latency_ms=latency_ms,
                            error=error_msg,
                            prompt_tokens=meta.get("prompt_tokens", 0),
                            completion_tokens=meta.get("completion_tokens", 0),
                            cost_usd=meta.get("cost_usd", 0.0),
                            retries=meta.get("retries", 0),
                        ))
                        if lf_span:
                            try:
                                lf_span.score_trace(
                                    name=f"{node_name}_json_valid",
                                    value=1.0 if success else 0.0,
                                )
                            except Exception:
                                pass
                        log.info("worker.agent_done", run_id=run_id, agent=node_name, latency_ms=latency_ms)

                        if node_name in ("market_research", "competitor") and completed >= {"market_research", "competitor"}:
                            agent_timings["revenue_model"] = time.monotonic()
                            await publish("agent_start", {"agent": "revenue_model", "label": AGENT_LABELS["revenue_model"]})
                        elif node_name == "revenue_model":
                            agent_timings["mvp_plan"] = time.monotonic()
                            await publish("agent_start", {"agent": "mvp_plan", "label": AGENT_LABELS["mvp_plan"]})
                        elif node_name == "mvp_plan":
                            agent_timings["synthesis"] = time.monotonic()
                            await publish("agent_start", {"agent": "synthesis", "label": AGENT_LABELS["synthesis"]})
                        elif node_name == "synthesis":
                            agent_timings["pitch_deck"] = time.monotonic()
                            await publish("agent_start", {"agent": "pitch_deck", "label": AGENT_LABELS["pitch_deck"]})

        except asyncio.TimeoutError:
            log.error("worker.pipeline_timeout", run_id=run_id, timeout=PIPELINE_TIMEOUT)
            await publish("pipeline_error", {"error": "Pipeline timed out after 5 minutes"})
        except Exception as e:
            log.error("worker.pipeline_error", run_id=run_id, error=str(e))
            await publish("pipeline_error", {"error": "Pipeline failed. Please try again."})

    # Persist to Supabase (outside Langfuse span)
    try:
        saved = await save_run(domain, selected_idea, agent_outputs, user_id=user_id)
        actual_run_id = saved["id"] if saved else run_id
    except Exception as e:
        log.error("worker.save_error", run_id=run_id, error=str(e))

    flush()
    await publish("pipeline_done", {"run_id": actual_run_id})
    total_ms = int((time.monotonic() - pipeline_start) * 1000)
    log.info("worker.pipeline_done", run_id=run_id, total_ms=total_ms)
