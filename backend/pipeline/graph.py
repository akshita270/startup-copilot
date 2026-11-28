"""
LangGraph StateGraph for the startup pipeline.

Flow:
  START
  ├── market_research  (Tavily + Wikipedia + LLM)  ─┐
  └── competitor       (Tavily + LLM)               ─┤ fan-in
                                                      ↓
                                               revenue_model  (Calculator + LLM)
                                                      ↓
                                                  mvp_plan    (LLM)
                                                      ↓
                                                  synthesis   (LLM)
                                                      ↓
                                                  pitch_deck  (LLM)
                                                      ↓
                                                     END
"""
import structlog
from langgraph.graph import StateGraph, END, START

from pipeline.state import PipelineState
from agents.market_agent import run_market_agent
from agents.competitor_agent import run_competitor_agent
from agents.revenue_agent import run_revenue_agent
from agents.mvp_agent import run_mvp_agent
from agents.synthesis_agent import run_synthesis_agent
from agents.pitch_agent import run_pitch_agent

log = structlog.get_logger()


async def market_research_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="market_research", run_id=state["run_id"])
        result = await run_market_agent(state)
        log.info("node.done", node="market_research", run_id=state["run_id"])
        return {"market_research": result}
    except Exception as e:
        log.error("node.error", node="market_research", error=str(e))
        return {"market_research": {}, "errors": [f"market_research: {e}"]}


async def competitor_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="competitor", run_id=state["run_id"])
        result = await run_competitor_agent(state)
        log.info("node.done", node="competitor", run_id=state["run_id"])
        return {"competitor": result}
    except Exception as e:
        log.error("node.error", node="competitor", error=str(e))
        return {"competitor": {}, "errors": [f"competitor: {e}"]}


async def revenue_model_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="revenue_model", run_id=state["run_id"])
        result = await run_revenue_agent(state)
        log.info("node.done", node="revenue_model", run_id=state["run_id"])
        return {"revenue_model": result}
    except Exception as e:
        log.error("node.error", node="revenue_model", error=str(e))
        return {"revenue_model": {}, "errors": [f"revenue_model: {e}"]}


async def mvp_plan_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="mvp_plan", run_id=state["run_id"])
        result = await run_mvp_agent(state)
        log.info("node.done", node="mvp_plan", run_id=state["run_id"])
        return {"mvp_plan": result}
    except Exception as e:
        log.error("node.error", node="mvp_plan", error=str(e))
        return {"mvp_plan": {}, "errors": [f"mvp_plan: {e}"]}


async def synthesis_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="synthesis", run_id=state["run_id"])
        result = await run_synthesis_agent(state)
        log.info("node.done", node="synthesis", run_id=state["run_id"])
        return {"synthesis": result}
    except Exception as e:
        log.error("node.error", node="synthesis", error=str(e))
        return {"synthesis": {}, "errors": [f"synthesis: {e}"]}


async def pitch_deck_node(state: PipelineState) -> dict:
    try:
        log.info("node.start", node="pitch_deck", run_id=state["run_id"])
        result = await run_pitch_agent(state)
        log.info("node.done", node="pitch_deck", run_id=state["run_id"])
        return {"pitch_deck": result}
    except Exception as e:
        log.error("node.error", node="pitch_deck", error=str(e))
        return {"pitch_deck": {}, "errors": [f"pitch_deck: {e}"]}


def build_graph():
    workflow = StateGraph(PipelineState)

    # Register nodes
    workflow.add_node("market_research", market_research_node)
    workflow.add_node("competitor", competitor_node)
    workflow.add_node("revenue_model", revenue_model_node)
    workflow.add_node("mvp_plan", mvp_plan_node)
    workflow.add_node("synthesis", synthesis_node)
    workflow.add_node("pitch_deck", pitch_deck_node)

    # Fan-out: START → market_research + competitor (run in parallel)
    workflow.add_edge(START, "market_research")
    workflow.add_edge(START, "competitor")

    # Fan-in: both must complete before revenue_model runs
    workflow.add_edge("market_research", "revenue_model")
    workflow.add_edge("competitor", "revenue_model")

    # Sequential chain after fan-in
    workflow.add_edge("revenue_model", "mvp_plan")
    workflow.add_edge("mvp_plan", "synthesis")
    workflow.add_edge("synthesis", "pitch_deck")
    workflow.add_edge("pitch_deck", END)

    return workflow.compile()


# Module-level compiled graph (singleton)
pipeline_graph = build_graph()
