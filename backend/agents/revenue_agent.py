"""
Agent 4 — Revenue Model
Uses Calculator tool to validate unit economics after LLM generation + Pydantic validation.
"""
import asyncio
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion
from agents.tools import calculate_unit_economics
from agents.schemas import RevenueModelOutput

SYSTEM_PROMPT = """You are a startup revenue and business model strategist.
You design pragmatic, validated monetization strategies for early-stage companies.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences."""

USER_TEMPLATE = """Design a revenue model strategy for this startup.

Startup: {name}
Problem: {problem}
Target User: {target_user}
Category: {category}
Market TAM: {tam}
Positioning: {positioning}

Return a JSON object with exactly these keys:
{{
  "models": [
    {{
      "name": "model name (e.g. SaaS Subscription)",
      "description": "how it works in 1-2 sentences",
      "pricing_example": {{
        "tiers": [
          {{"tier": "Free/Starter", "price": "$0/mo", "features": ["feature 1", "feature 2"]}},
          {{"tier": "Pro", "price": "$X/mo", "features": ["feature 1", "feature 2", "feature 3"]}},
          {{"tier": "Enterprise", "price": "Custom", "features": ["everything + dedicated support"]}}
        ]
      }},
      "pros": ["pro 1", "pro 2", "pro 3"],
      "cons": ["con 1", "con 2"],
      "best_for": "what stage/type of company this works best for",
      "arpu_estimate": "estimated avg revenue per user e.g. $49"
    }}
  ],
  "recommended_model": "name of recommended primary model",
  "recommendation_rationale": "2-3 sentences on why this is the best choice for this startup",
  "revenue_projections": {{
    "year1": {{"customers": 100, "mrr": "$5,000", "arr": "$60,000"}},
    "year2": {{"customers": 500, "mrr": "$30,000", "arr": "$360,000"}},
    "year3": {{"customers": 2000, "mrr": "$150,000", "arr": "$1,800,000"}}
  }},
  "unit_economics": {{
    "arpu_estimate": "e.g. $49",
    "cac_estimate": "e.g. $120",
    "ltv_estimate": "e.g. $960",
    "ltv_cac_ratio": "e.g. 8:1",
    "payback_period": "e.g. 4 months"
  }}
}}

Include exactly 2-3 revenue models."""


async def run_revenue_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    market = context.get("market_research", {})
    competitor = context.get("competitor", {})

    tam = market.get("tam", {})
    tam_value = tam.get("value", "Unknown") if isinstance(tam, dict) else str(tam)

    pos = competitor.get("positioning_recommendation", {})
    pos_strategy = pos.get("strategy", "N/A") if isinstance(pos, dict) else str(pos)

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        category=idea.get("category", "SaaS"),
        tam=tam_value,
        positioning=pos_strategy,
    )

    last_error = None
    total_tokens = {"prompt_tokens": 0, "completion_tokens": 0, "cost_usd": 0.0}
    for attempt in range(2):
        try:
            response, usage = await chat_completion(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                temperature=0.5,
                max_tokens=8192,
                agent_name="revenue_model",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)

            # Calculator tool — recompute unit economics from LLM-generated estimates
            unit_econ = result.get("unit_economics", {})
            arpu_str = unit_econ.get("arpu_estimate", "")
            cac_str = unit_econ.get("cac_estimate", "")
            if arpu_str and cac_str:
                calculated = calculate_unit_economics(arpu_str=arpu_str, cac_str=cac_str)
                result["unit_economics"]["calculated"] = calculated

            validated = RevenueModelOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
