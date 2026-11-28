from typing import TypedDict, Annotated
import operator


class PipelineState(TypedDict):
    # Inputs
    domain: str
    selected_idea: dict
    run_id: str
    user_id: str
    # Agent outputs (populated as nodes run)
    market_research: dict
    competitor: dict
    revenue_model: dict
    mvp_plan: dict
    synthesis: dict
    pitch_deck: dict
    # Merged across parallel nodes
    errors: Annotated[list[str], operator.add]


def initial_state(domain: str, selected_idea: dict, run_id: str, user_id: str) -> PipelineState:
    return PipelineState(
        domain=domain,
        selected_idea=selected_idea,
        run_id=run_id,
        user_id=user_id,
        market_research={},
        competitor={},
        revenue_model={},
        mvp_plan={},
        synthesis={},
        pitch_deck={},
        errors=[],
    )
