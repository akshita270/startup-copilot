"""
Agent 5 — MVP Planner
LLM + Pydantic output validation.
"""
import asyncio
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion
from agents.schemas import MvpPlanOutput

SYSTEM_PROMPT = """You are a CTO-level technical advisor for early-stage startups.
You design lean, practical MVPs that validate core assumptions without over-engineering.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences."""

USER_TEMPLATE = """Create an MVP plan for this startup.

Startup: {name}
Problem: {problem}
Target User: {target_user}
Category: {category}
Revenue Model: {revenue_model}
Key Differentiators: {differentiators}

Return a JSON object with exactly these keys:
{{
  "core_features_v1": [
    {{"feature": "name", "description": "what it does", "priority": "Must Have", "rationale": "why essential"}}
  ],
  "nice_to_have_v2": [
    {{"feature": "name", "description": "what it does", "priority": "Should Have"}}
  ],
  "tech_stack": {{
    "frontend": {{"technology": "e.g. React", "reason": "why"}},
    "backend": {{"technology": "e.g. FastAPI", "reason": "why"}},
    "database": {{"technology": "e.g. Supabase", "reason": "why"}},
    "auth": {{"technology": "e.g. Supabase Auth", "reason": "why"}},
    "hosting": {{"technology": "e.g. Vercel", "reason": "why"}}
  }},
  "timeline": [
    {{"week": "Week 1-2", "milestone": "name", "deliverables": ["item 1", "item 2"]}},
    {{"week": "Week 3-4", "milestone": "name", "deliverables": ["item 1", "item 2"]}},
    {{"week": "Week 5-8", "milestone": "name", "deliverables": ["item 1", "item 2"]}},
    {{"week": "Week 9-12", "milestone": "MVP Launch", "deliverables": ["beta launch", "first users"]}}
  ],
  "team_roles": [
    {{"role": "title", "type": "Founder/Hire/Contractor", "responsibilities": ["resp 1", "resp 2"]}}
  ],
  "success_metrics": [
    {{"metric": "name", "target": "e.g. 100 signups", "measurement": "how"}}
  ],
  "risks": [
    {{"risk": "description", "probability": "High/Medium/Low", "mitigation": "how"}}
  ]
}}

Include 4 v1 features, 3 v2 features, 3 team roles, 3 success metrics, 3 risks. Be concise."""


async def run_mvp_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    revenue = context.get("revenue_model", {})
    competitor = context.get("competitor", {})

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Unknown"),
        problem=idea.get("problem", ""),
        target_user=idea.get("target_user", ""),
        category=idea.get("category", "SaaS"),
        revenue_model=revenue.get("recommended_model", "SaaS Subscription"),
        differentiators=", ".join(
            (competitor.get("positioning_recommendation", {}) or {}).get("key_differentiators", [])
            if isinstance(competitor.get("positioning_recommendation"), dict) else []
        ) or "N/A",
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
                agent_name="mvp_plan",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)
            validated = MvpPlanOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
