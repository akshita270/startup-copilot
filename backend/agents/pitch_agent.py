"""
Agent 7 — Pitch Deck Generator
Produces a slide-by-slide outline for an investor pitch deck.
"""
import asyncio
from utils.json_parser import extract_and_parse_json
from utils.groq_client import chat_completion
from agents.schemas import PitchDeckOutput

SYSTEM_PROMPT = """You are an expert pitch deck consultant who has helped startups raise from top-tier VCs.
You write compelling, investor-grade pitch narratives with strong data and clear storytelling.
You MUST respond with ONLY a valid JSON object. No explanation, no markdown, no code fences."""

USER_TEMPLATE = """Create a complete investor pitch deck outline for this startup.

=== STARTUP BRIEF ===
Name: {name}
Tagline: {tagline}
Headline: {headline}
Problem: {problem}
Solution: {solution}
Why Now: {why_now}
Business Model: {business_model}
TAM: {tam}
Revenue Model: {revenue_model}
Year 3 ARR: {arr_y3}
Positioning: {positioning}
Core Features: {core_features}
Ask: {ask}

Return a JSON object with exactly this structure:
{{
  "deck_title": "{name} — Investor Pitch Deck",
  "slides": [
    {{
      "slide_number": 1,
      "title": "Cover",
      "layout": "cover",
      "key_points": ["startup name", "tagline", "your name + contact"],
      "speaker_notes": "Brief opening hook to grab attention"
    }},
    {{
      "slide_number": 2,
      "title": "The Problem",
      "layout": "content",
      "key_points": ["pain point 1 with stat", "pain point 2 with stat", "who feels this pain"],
      "speaker_notes": "Open with a relatable story or shocking stat"
    }},
    {{
      "slide_number": 3,
      "title": "Our Solution",
      "layout": "content",
      "key_points": ["what you do", "how it works briefly", "key UVP"],
      "speaker_notes": "Show, don't tell — describe the aha moment"
    }},
    {{
      "slide_number": 4,
      "title": "Market Opportunity",
      "layout": "metrics",
      "key_points": ["TAM: {tam}", "SAM: {sam}", "SOM: first 3 years"],
      "speaker_notes": "Explain the methodology behind the numbers"
    }},
    {{
      "slide_number": 5,
      "title": "Competitive Landscape",
      "layout": "table",
      "key_points": ["competitor 1 weakness", "competitor 2 weakness", "our differentiator"],
      "speaker_notes": "Show the 2x2 matrix positioning — don't trash competitors"
    }},
    {{
      "slide_number": 6,
      "title": "Business Model",
      "layout": "content",
      "key_points": ["pricing tier 1", "pricing tier 2", "unit economics (LTV:CAC)"],
      "speaker_notes": "Make the math simple and believable"
    }},
    {{
      "slide_number": 7,
      "title": "MVP & Traction",
      "layout": "timeline",
      "key_points": ["core feature 1", "core feature 2", "launch milestone"],
      "speaker_notes": "Any early signals, waitlist, beta users — mention here"
    }},
    {{
      "slide_number": 8,
      "title": "Go-To-Market Strategy",
      "layout": "content",
      "key_points": ["channel 1 strategy", "channel 2 strategy", "first 100 customers plan"],
      "speaker_notes": "Be specific about acquisition channels and costs"
    }},
    {{
      "slide_number": 9,
      "title": "Financial Projections",
      "layout": "metrics",
      "key_points": ["Year 1 ARR: {arr_y1}", "Year 2 ARR: {arr_y2}", "Year 3 ARR: {arr_y3}"],
      "speaker_notes": "Walk through key assumptions — show you know your numbers"
    }},
    {{
      "slide_number": 10,
      "title": "The Team",
      "layout": "team",
      "key_points": ["Founder/CEO — background", "CTO — background", "Advisor — credibility"],
      "speaker_notes": "Why is THIS team uniquely positioned to win this market?"
    }},
    {{
      "slide_number": 11,
      "title": "The Ask",
      "layout": "cta",
      "key_points": ["raise amount", "use of funds breakdown", "what you'll achieve with this"],
      "speaker_notes": "Be specific. Investors respect founders who know their numbers"
    }}
  ]
}}

Fill in ALL key_points and speaker_notes with specific, relevant content for THIS startup."""


async def run_pitch_agent(context: dict) -> dict:
    idea = context.get("selected_idea", {})
    synthesis = context.get("synthesis", {})
    market = context.get("market_research", {})
    revenue = context.get("revenue_model", {})
    mvp = context.get("mvp_plan", {})
    competitor = context.get("competitor", {})

    one_pager = synthesis.get("one_pager", {})
    projections = revenue.get("revenue_projections", {})
    core_features = ", ".join(
        f.get("feature", "") for f in mvp.get("core_features_v1", [])[:3]
    )

    prompt = USER_TEMPLATE.format(
        name=idea.get("name", "Our Startup"),
        tagline=idea.get("tagline", ""),
        headline=one_pager.get("headline", idea.get("tagline", "")),
        problem=one_pager.get("the_problem", idea.get("problem", "")),
        solution=one_pager.get("the_solution", idea.get("uvp", "")),
        why_now=one_pager.get("why_now", "Strong market tailwinds"),
        business_model=one_pager.get("business_model", revenue.get("recommended_model", "SaaS")),
        tam=market.get("tam", {}).get("value", "N/A"),
        sam=market.get("sam", {}).get("value", "N/A"),
        revenue_model=revenue.get("recommended_model", "SaaS"),
        arr_y1=projections.get("year1", {}).get("arr", "N/A"),
        arr_y2=projections.get("year2", {}).get("arr", "N/A"),
        arr_y3=projections.get("year3", {}).get("arr", "N/A"),
        positioning=competitor.get("positioning_recommendation", {}).get("strategy", "N/A"),
        core_features=core_features or "Core product features",
        ask=one_pager.get("ask", "Seed funding"),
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
                agent_name="pitch_deck",
            )
            total_tokens["prompt_tokens"] += usage["prompt_tokens"]
            total_tokens["completion_tokens"] += usage["completion_tokens"]
            total_tokens["cost_usd"] += usage["cost_usd"]
            result = extract_and_parse_json(response)
            validated = PitchDeckOutput(**result)
            out = validated.model_dump()
            out["_meta"] = {**total_tokens, "retries": attempt}
            return out
        except Exception as e:
            last_error = e
            if attempt == 0:
                await asyncio.sleep(1)

    raise last_error
