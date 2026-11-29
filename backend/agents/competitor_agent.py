"""
Agent 3 — Competitor Analysis
Uses Tavily search to find real competitors, then LLM + Pydantic validation.
"""
import asyncio
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion
from agents.tools import tavily_search, format_search_results
from agents.schemas import CompetitorOutput

SYSTEM_PROMPT = """You are a competitive intelligence analyst specializing in startup landscapes.
You identify real, named competitors with accurate information and strategic positioning gaps.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences."""

USER_TEMPLATE = """Conduct a competitive analysis for this startup.

Startup: {name}
Tagline: {tagline}
Domain: {domain}
Market context: {opportunity_summary}

=== REAL WEB RESEARCH ON COMPETITORS ===
{web_context}

Return a JSON object with exactly these keys:
{{
  "competitors": [
    {{
      "name": "real company name",
      "website": "company.com",
      "founded": "year",
      "pricing": "e.g. Free / $29/mo / Enterprise",
      "strengths": ["strength 1", "strength 2", "strength 3"],
      "weaknesses": ["weakness 1", "weakness 2"],
      "target_market": "who they primarily serve",
      "funding": "e.g. Series B, $45M raised or Bootstrapped"
    }}
  ],
  "competitive_gap": {{
    "description": "2-3 sentences on the key gap in the market",
    "gap_areas": ["specific gap 1", "specific gap 2", "specific gap 3"]
  }},
  "positioning_recommendation": {{
    "strategy": "e.g. Premium niche player, Low-cost disruptor, Vertical specialist",
    "rationale": "2-3 sentences explaining why this positioning wins",
    "key_differentiators": ["differentiator 1", "differentiator 2", "differentiator 3"]
  }},
  "competitive_matrix": {{
    "dimensions": ["Price", "Ease of Use", "Features", "Customer Support", "Integration"],
    "our_scores": [7, 9, 8, 9, 7],
    "avg_competitor_scores": [5, 6, 8, 5, 6]
  }}
}}

Include exactly 4-5 real competitors. Use the web research to identify real companies."""


async def run_competitor_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    market = context.get("market_research", {})
    domain = context.get("domain", "")

    # Tool call — search for real competitors
    search_query = f"{idea.get('name', '')} {domain} competitors alternatives startups 2024"
    search_results = await tavily_search(search_query, max_results=5)
    web_context = format_search_results(search_results)
    sources = [r["url"] for r in search_results if r.get("url")]

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        tagline=idea.get("tagline", ""),
        domain=domain,
        opportunity_summary=market.get("opportunity_summary", "N/A"),
        web_context=web_context,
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
                agent_name="competitor",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)
            result["web_sources"] = sources
            validated = CompetitorOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
