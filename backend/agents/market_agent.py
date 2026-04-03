"""
Agent 2 — Market Research
Produces TAM/SAM/SOM, trends, customer persona, pain points, and opportunity summary.
"""
from utils.groq_client import chat_completion
from utils.json_parser import extract_and_parse_json

SYSTEM_PROMPT = """You are a senior market research analyst with expertise in startup markets.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences.
Every string value must use straight double quotes. No trailing commas allowed."""

USER_TEMPLATE = """Perform a market research analysis for this startup.

Startup: {name}
Tagline: {tagline}
Problem: {problem}
Target User: {target_user}
Domain: {domain}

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

Replace ALL placeholder values with real specific content for {name} in the {domain} space."""


async def run_market_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        tagline=idea.get("tagline", ""),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        domain=context.get("domain", ""),
    )

    response = await chat_completion(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=prompt,
        temperature=0.5,
        max_tokens=2000,
    )

    return extract_and_parse_json(response)
