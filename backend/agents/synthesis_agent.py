"""
Agent 6 — Synthesis Agent
Combines all prior outputs into a clean executive summary / startup brief.
"""
import asyncio
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion
from agents.schemas import SynthesisOutput

SYSTEM_PROMPT = """You are a senior startup advisor and storyteller.
You synthesize complex research into clear, compelling executive briefs.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences."""

USER_TEMPLATE = """Synthesize all research below into a cohesive startup brief.

=== STARTUP IDEA ===
Name: {name}
Tagline: {tagline}
Problem: {problem}
Target User: {target_user}
UVP: {uvp}

=== MARKET RESEARCH SUMMARY ===
TAM: {tam}
SAM: {sam}
Opportunity: {opportunity}

=== COMPETITOR POSITIONING ===
Strategy: {positioning}
Gap: {gap}

=== REVENUE MODEL ===
Recommended: {revenue_model}
Rationale: {revenue_rationale}
Year 3 ARR: {arr_y3}

=== MVP PLAN ===
Core Features: {core_features}
Timeline to Launch: 12 weeks
Team Size Needed: {team_size}

Return a JSON object with exactly these keys:
{{
  "executive_summary": "3-4 sentence high-level summary of the entire startup",
  "one_pager": {{
    "headline": "punchy 8-12 word headline for the startup",
    "the_problem": "2-3 sentences on the problem",
    "the_solution": "2-3 sentences on the solution",
    "why_now": "2-3 sentences on market timing / why this is the right moment",
    "business_model": "1-2 sentences on how you make money",
    "traction_goal": "What success looks like in 6 months",
    "ask": "What the startup needs right now (funding, partnerships, customers)"
  }},
  "key_metrics": [
    {{"metric": "name", "value": "value", "context": "why it matters"}}
  ],
  "startup_score": {{
    "overall": 78,
    "market_opportunity": 85,
    "execution_difficulty": 65,
    "competitive_moat": 70,
    "revenue_potential": 80,
    "commentary": "1-2 sentence overall assessment"
  }},
  "next_steps": [
    {{"step": "action item", "priority": "Immediate/Short-term/Long-term", "owner": "Founder/Technical/Business"}}
  ]
}}

Include 4-5 key metrics and 6 next steps."""


async def run_synthesis_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    market = context.get("market_research", {})
    competitor = context.get("competitor", {})
    revenue = context.get("revenue_model", {})
    mvp = context.get("mvp_plan", {})

    core_features = ", ".join(
        f.get("feature", "") for f in mvp.get("core_features_v1", [])[:4]
    )
    team_size = len(mvp.get("team_roles", [])) or 3
    arr_y3 = revenue.get("revenue_projections", {}).get("year3", {}).get("arr", "N/A")

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        tagline=idea.get("tagline", ""),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        uvp=idea.get("uvp", ""),
        tam=market.get("tam", {}).get("value", "N/A"),
        sam=market.get("sam", {}).get("value", "N/A"),
        opportunity=market.get("opportunity_summary", "N/A"),
        positioning=competitor.get("positioning_recommendation", {}).get("strategy", "N/A"),
        gap=competitor.get("competitive_gap", {}).get("description", "N/A"),
        revenue_model=revenue.get("recommended_model", "SaaS"),
        revenue_rationale=revenue.get("recommendation_rationale", "N/A"),
        arr_y3=arr_y3,
        core_features=core_features or "N/A",
        team_size=team_size,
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
                agent_name="synthesis",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)
            validated = SynthesisOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
