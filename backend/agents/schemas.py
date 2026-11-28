"""
Pydantic output schemas for each agent.
Every LLM output is validated against these before passing downstream.
"""
from pydantic import BaseModel, Field
from typing import Optional


class MarketResearchOutput(BaseModel):
    tam: dict
    sam: dict
    som: dict
    market_trends: list[dict]
    customer_persona: dict
    pain_points: list[dict]
    opportunity_summary: str
    web_sources: list[str] = Field(default_factory=list)


class CompetitorOutput(BaseModel):
    competitors: list[dict]
    competitive_gap: dict
    positioning_recommendation: dict
    competitive_matrix: dict
    web_sources: list[str] = Field(default_factory=list)


class RevenueModelOutput(BaseModel):
    models: list[dict]
    recommended_model: str
    recommendation_rationale: str
    revenue_projections: dict
    unit_economics: dict


class MvpPlanOutput(BaseModel):
    core_features_v1: list[dict]
    nice_to_have_v2: list[dict]
    tech_stack: dict
    timeline: list[dict]
    team_roles: list[dict]
    success_metrics: list[dict]
    risks: list[dict]


class SynthesisOutput(BaseModel):
    executive_summary: str
    one_pager: dict
    key_metrics: list[dict]
    startup_score: dict
    next_steps: list[dict]


class PitchDeckOutput(BaseModel):
    deck_title: str
    slides: list[dict]
