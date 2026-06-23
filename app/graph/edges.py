"""
edges.py  (graph)
-----------------
Conditional edge functions for the LangGraph pipeline.

Current conditional after Quality node:
  • score ≥ 7 AND approved  →  proceed to documentation
  • score < 7 OR not approved  →  loop back to coding (max 2 attempts)
  • After 2 coding attempts   →  proceed to documentation regardless
"""

from app.graph.state import WorkflowState
from app.core.constants import AgentName


def should_continue_after_quality(state: WorkflowState) -> str:
    """
    Decide the next step based on QualityAgent's approval verdict.

    Returns:
        "documentation" — code approved, proceed
        "coding"        — code rejected, redo (LangGraph loops back)
    """
    quality_output = state.get("quality_output", {})
    approved = quality_output.get("approved", False)
    score    = quality_output.get("overall_score", 0)

    if approved and score >= 7:
        return "documentation"

    # Count how many times coding has already run to avoid infinite loops
    completed      = state.get("completed_agents", [])
    coding_attempts = completed.count(AgentName.CODING)

    if coding_attempts >= 2:
        # Two attempts made — proceed to documentation regardless
        return "documentation"

    return "coding"
