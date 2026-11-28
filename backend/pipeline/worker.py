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
import structlog

from pipeline.graph import pipeline_graph
from pipeline.state import initial_state
from database import save_run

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

    async def publish(event: str, data: dict):
        payload = json.dumps({"event": event, **data})
        # Store for late-joining SSE subscribers (replay buffer, 10 min TTL)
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

    # Market research + competitor run in parallel from the start
    await publish("agent_start", {"agent": "market_research", "label": AGENT_LABELS["market_research"]})
    await publish("agent_start", {"agent": "competitor", "label": AGENT_LABELS["competitor"]})

    try:
        async for update in pipeline_graph.astream(state, stream_mode="updates"):
            for node_name, node_output in update.items():
                label = AGENT_LABELS.get(node_name, node_name)

                if node_name == "errors" or not isinstance(node_output, dict):
                    continue

                # Notify frontend: agent completed
                agent_data = node_output.get(node_name, {})
                await publish("agent_done", {
                    "agent": node_name,
                    "label": label,
                    "output": agent_data,
                })
                agent_outputs[node_name] = agent_data
                completed.add(node_name)
                log.info("worker.agent_done", run_id=run_id, agent=node_name)

                # Emit start for the next agent based on graph topology
                if node_name in ("market_research", "competitor") and completed >= {"market_research", "competitor"}:
                    await publish("agent_start", {"agent": "revenue_model", "label": AGENT_LABELS["revenue_model"]})
                elif node_name == "revenue_model":
                    await publish("agent_start", {"agent": "mvp_plan", "label": AGENT_LABELS["mvp_plan"]})
                elif node_name == "mvp_plan":
                    await publish("agent_start", {"agent": "synthesis", "label": AGENT_LABELS["synthesis"]})
                elif node_name == "synthesis":
                    await publish("agent_start", {"agent": "pitch_deck", "label": AGENT_LABELS["pitch_deck"]})

    except Exception as e:
        log.error("worker.pipeline_error", run_id=run_id, error=str(e))
        await publish("pipeline_error", {"error": str(e)})

    # Persist to Supabase
    try:
        saved = await save_run(domain, selected_idea, agent_outputs, user_id=user_id)
        actual_run_id = saved["id"] if saved else run_id
    except Exception as e:
        log.error("worker.save_error", run_id=run_id, error=str(e))
        actual_run_id = run_id

    await publish("pipeline_done", {"run_id": actual_run_id})
    log.info("worker.pipeline_done", run_id=run_id)
