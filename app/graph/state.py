"""
state.py  (graph)
-----------------
Shared state passed between all LangGraph nodes.

5-node pipeline (4 LLM calls + 1 Python coordinator):
  Coordinator → Analysis → Coding → Quality → Documentation

Think of WorkflowState as a shared notebook:
  - Every node reads what previous nodes wrote
  - Every node adds its own section
"""

from typing import TypedDict


class WorkflowState(TypedDict):
    # ── Input ──────────────────────────────────────────────────────
    workflow_id:      str   # DB record ID for this pipeline run
    user_requirement: str   # Raw requirement text from the user

    # ── Coordinator output (Python-only, no LLM) ──────────────────
    execution_plan: list[str]   # Steps the pipeline will execute
    retry_count:    int         # Number of coding retries so far

    # ── LLM agent outputs (4 LLM calls total) ─────────────────────
    analysis_output:      dict   # AnalysisOutput  (Req + Design merged)
    coding_output:        dict   # CodingOutput
    quality_output:       dict   # QualityOutput   (Testing + Review merged)
    documentation_output: dict   # DocumentationOutput

    # ── Pipeline tracking ──────────────────────────────────────────
    current_agent:    str         # Agent running right now
    errors:           list[str]   # Non-fatal errors collected during run
    completed_agents: list[str]   # Agents that finished successfully


def create_initial_state(workflow_id: str, user_requirement: str) -> WorkflowState:
    """Create a blank initial state when a workflow starts."""
    return WorkflowState(
        workflow_id=workflow_id,
        user_requirement=user_requirement,
        execution_plan=[],
        retry_count=0,
        analysis_output={},
        coding_output={},
        quality_output={},
        documentation_output={},
        current_agent="",
        errors=[],
        completed_agents=[],
    )
