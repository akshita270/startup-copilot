"""
Pydantic output schemas for each agent.
Every LLM output is validated against these before passing downstream.
Fields that the LLM might omit are made Optional with safe defaults.
"""
from pydantic import BaseModel, Field
from typing import Optional


class MarketResearchOutput(BaseModel):
    tam: dict = Field(default_factory=dict)
    sam: dict = Field(default_factory=dict)
    som: dict = Field(default_factory=dict)
    market_trends: list[dict] = Field(default_factory=list)
    customer_persona: dict = Field(default_factory=dict)
    pain_points: list[dict] = Field(default_factory=list)
    opportunity_summary: str = ""
    web_sources: list[str] = Field(default_factory=list)


class CompetitorOutput(BaseModel):
    competitors: list[dict] = Field(default_factory=list)
    competitive_gap: dict = Field(default_factory=dict)
    positioning_recommendation: dict = Field(default_factory=dict)
    competitive_matrix: dict = Field(default_factory=dict)
    web_sources: list[str] = Field(default_factory=list)


class RevenueModelOutput(BaseModel):
    models: list[dict] = Field(default_factory=list)
    recommended_model: str = ""
    recommendation_rationale: str = ""
    revenue_projections: dict = Field(default_factory=dict)
    unit_economics: dict = Field(default_factory=dict)


class MvpPlanOutput(BaseModel):
    core_features_v1: list[dict] = Field(default_factory=list)
    nice_to_have_v2: list[dict] = Field(default_factory=list)
    tech_stack: dict = Field(default_factory=dict)
    timeline: list[dict] = Field(default_factory=list)
    team_roles: list[dict] = Field(default_factory=list)
    success_metrics: list[dict] = Field(default_factory=list)
    risks: list[dict] = Field(default_factory=list)


class SynthesisOutput(BaseModel):
    executive_summary: str = ""
    one_pager: dict = Field(default_factory=dict)
    key_metrics: list[dict] = Field(default_factory=list)
    startup_score: dict = Field(default_factory=dict)
    next_steps: list[dict] = Field(default_factory=list)


class PitchDeckOutput(BaseModel):
    deck_title: str = ""
    slides: list[dict] = Field(default_factory=list)
