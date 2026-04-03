"""
Agent 4 — Revenue Model
Suggests 2-3 monetization strategies with pros/cons and a recommendation.
"""
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion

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
      "arpu_estimate": "estimated avg revenue per user"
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
    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        category=idea.get("category", "SaaS"),
        tam=market.get("tam", {}).get("value", "Unknown"),
        positioning=competitor.get("positioning_recommendation", {}).get("strategy", "N/A"),
    )

    response = await chat_completion(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=prompt,
        temperature=0.5,
        max_tokens=2000,
    )

    return extract_and_parse_json(response)
