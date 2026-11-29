"""
Agent 1 — Idea Generation
Takes a domain keyword and returns 3-5 startup concepts as structured data.
"""
import json
import re
from utils.groq_client import chat_completion

SYSTEM_PROMPT = """You are a world-class startup ideation consultant with deep expertise across tech verticals.
Your task is to generate original, viable, and differentiated startup ideas for a given domain.
Always respond with ONLY valid JSON — no markdown, no explanation, no code fences."""

USER_TEMPLATE = """Generate 4 startup ideas for the domain: "{domain}"

Return a JSON array of exactly 4 objects. Each object must have these exact keys:
- "name": startup name (catchy, 1-3 words)
- "tagline": one-liner pitch (max 12 words)
- "problem": the core problem it solves (1-2 sentences)
- "target_user": who the primary user is (specific, not vague)
- "uvp": unique value proposition — what makes it different (1-2 sentences)
- "category": one of: B2B SaaS, B2C App, Marketplace, API/Dev Tools, Consumer, Enterprise

Example format:
[
  {{
    "name": "...",
    "tagline": "...",
    "problem": "...",
    "target_user": "...",
    "uvp": "...",
    "category": "..."
  }}
]

Domain: {domain}"""


async def run_idea_agent(domain: str) -> list[dict]:
    response, _usage = await chat_completion(
        system_prompt=SYSTEM_PROMPT,
        user_prompt=USER_TEMPLATE.format(domain=domain),
        temperature=0.85,
        max_tokens=2048,
    )

    # Strip markdown fences if the model wraps output anyway
    cleaned = re.sub(r"```(?:json)?|```", "", response).strip()

    # Find JSON array
    match = re.search(r"\[.*\]", cleaned, re.DOTALL)
    if not match:
        raise ValueError(f"Idea agent returned no JSON array. Raw: {response[:300]}")

    ideas = json.loads(match.group(0))
    if not isinstance(ideas, list) or len(ideas) == 0:
        raise ValueError("Idea agent returned empty list")

    return ideas
