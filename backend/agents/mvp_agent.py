"""
Agent 5 — MVP Planner
LLM + Pydantic output validation.
"""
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
    {{
      "feature": "feature name",
      "description": "what it does",
      "priority": "Must Have",
      "rationale": "why it's essential for v1"
    }}
  ],
  "nice_to_have_v2": [
    {{
      "feature": "feature name",
      "description": "what it does",
      "priority": "Should Have"
    }}
  ],
  "tech_stack": {{
    "frontend": {{"technology": "e.g. React", "reason": "why"}},
    "backend": {{"technology": "e.g. FastAPI / Node.js", "reason": "why"}},
    "database": {{"technology": "e.g. PostgreSQL / Supabase", "reason": "why"}},
    "auth": {{"technology": "e.g. Supabase Auth / Auth0", "reason": "why"}},
    "hosting": {{"technology": "e.g. Vercel + Render", "reason": "why"}},
    "ai_ml": {{"technology": "e.g. OpenAI API / Groq", "reason": "why or N/A"}},
    "payments": {{"technology": "e.g. Stripe", "reason": "why or N/A"}}
  }},
  "timeline": [
    {{"week": "Week 1-2", "milestone": "milestone name", "deliverables": ["deliverable 1", "deliverable 2"]}},
    {{"week": "Week 3-4", "milestone": "milestone name", "deliverables": ["deliverable 1", "deliverable 2"]}},
    {{"week": "Week 5-8", "milestone": "milestone name", "deliverables": ["deliverable 1", "deliverable 2"]}},
    {{"week": "Week 9-12", "milestone": "MVP Launch", "deliverables": ["beta launch", "first 10 users"]}}
  ],
  "team_roles": [
    {{"role": "role title", "type": "Founder/Hire/Contractor", "responsibilities": ["resp 1", "resp 2"]}}
  ],
  "success_metrics": [
    {{"metric": "metric name", "target": "e.g. 100 signups in 30 days", "measurement": "how to measure"}}
  ],
  "risks": [
    {{"risk": "risk description", "probability": "High/Medium/Low", "mitigation": "how to mitigate"}}
  ]
}}

Include 4-6 v1 features, 3-4 v2 features, 3-4 team roles, 3-4 success metrics, and 3 risks."""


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
    for attempt in range(2):
        try:
            response = await chat_completion(
                system_prompt=SYSTEM_PROMPT,
                user_prompt=prompt,
                temperature=0.5,
                max_tokens=4096,
                agent_name="mvp_plan",
            )
            result = extract_and_parse_json(response)
            validated = MvpPlanOutput(**result)
            return validated.model_dump()
        except Exception as e:
            last_error = e
            if attempt == 0:
                import asyncio
                await asyncio.sleep(1)

    raise last_error
