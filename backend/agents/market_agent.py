"""
Agent 2 — Market Research
Uses Tavily search + Wikipedia for real context, then LLM + Pydantic validation.
"""
import asyncio
from utils.groq_client import chat_completion
from utils.json_parser import extract_and_parse_json
from agents.tools import tavily_search, wikipedia_search, format_search_results
from agents.schemas import MarketResearchOutput

SYSTEM_PROMPT = """You are a senior market research analyst with expertise in startup markets.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences.
Every string value must use straight double quotes. No trailing commas allowed."""

USER_TEMPLATE = """Perform a market research analysis for this startup.

Startup: {name}
Tagline: {tagline}
Problem: {problem}
Target User: {target_user}
Domain: {domain}

=== REAL WEB RESEARCH (use this to ground your analysis) ===
{web_context}

=== DOMAIN BACKGROUND (Wikipedia) ===
{wiki_context}

Respond with ONLY this JSON object (no other text before or after):
{{
  "tam": {{"value": "$4.2B", "description": "Total addressable market explanation"}},
  "sam": {{"value": "$800M", "description": "Serviceable addressable market explanation"}},
  "som": {{"value": "$40M", "description": "Realistic 3-year capture for this startup"}},
  "market_trends": [
    {{"trend": "trend name", "description": "why relevant", "impact": "High"}},
    {{"trend": "trend name", "description": "why relevant", "impact": "Medium"}},
    {{"trend": "trend name", "description": "why relevant", "impact": "High"}}
  ],
  "customer_persona": {{
    "name": "Persona Name",
    "age_range": "25-35",
    "role": "Job title",
    "goals": ["goal 1", "goal 2", "goal 3"],
    "frustrations": ["frustration 1", "frustration 2", "frustration 3"],
    "channels": ["channel 1", "channel 2"]
  }},
  "pain_points": [
    {{"point": "pain point", "severity": "High", "current_solution": "how they cope today"}},
    {{"point": "pain point", "severity": "Medium", "current_solution": "how they cope today"}},
    {{"point": "pain point", "severity": "High", "current_solution": "how they cope today"}}
  ],
  "opportunity_summary": "2-3 sentence summary of the market opportunity."
}}

Replace ALL placeholder values with real specific content for {name} in the {domain} space.
Use the web research above to inform your TAM/SAM/SOM numbers and market trends."""


async def run_market_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    domain = context.get("domain", "")

    # Tool calls — run Tavily and Wikipedia in parallel
    search_query = f"{idea.get('name', '')} {domain} market size TAM industry analysis 2024"
    wiki_query = f"{domain} industry market overview"

    search_results, wiki_summary = await asyncio.gather(
        tavily_search(search_query, max_results=5),
        wikipedia_search(wiki_query, sentences=6),
    )

    web_context = format_search_results(search_results)
    sources = [r["url"] for r in search_results if r.get("url")]

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        tagline=idea.get("tagline", ""),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        domain=domain,
        web_context=web_context,
        wiki_context=wiki_summary or "Not available.",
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
                agent_name="market_research",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)
            result["web_sources"] = sources
            validated = MarketResearchOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
