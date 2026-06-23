"""
workflow.py  (graph)
--------------------
5-node LangGraph SDLC pipeline. 4 LLM calls total.

Pipeline flow:

    START
      ↓
    coordinator     (Python, no LLM — sets execution_plan + retry_count)
      ↓
    analysis        (1 LLM call: Requirement + Design merged)
      ↓
    coding          (1 LLM call: full code generation)
      ↓
    quality         (1 LLM call: Testing + Review merged)
      ↓ (conditional)
    approved? YES → documentation  (1 LLM call)  → END
              NO  → coding  (max 2 retries, then forces documentation)

After END: workflow_service calls SummaryService.generate() — Python, no LLM.
"""

from langgraph.graph import StateGraph, END

from app.graph.state import WorkflowState
from app.graph.nodes import (
    coordinator_node,
    analysis_node,
    coding_node,
    quality_node,
    documentation_node,
)
from app.graph.edges import should_continue_after_quality
import structlog

logger = structlog.get_logger(__name__)


def build_sdlc_workflow():
    """
    Construct and compile the LangGraph SDLC workflow.

    Returns a compiled graph invoked with:
        await sdlc_workflow.ainvoke(initial_state)
    """
    graph = StateGraph(WorkflowState)

    # ── Register nodes ───────────────────────────────────────────────
    graph.add_node("coordinator",   coordinator_node)
    graph.add_node("analysis",      analysis_node)
    graph.add_node("coding",        coding_node)
    graph.add_node("quality",       quality_node)
    graph.add_node("documentation", documentation_node)

    # ── Fixed (unconditional) edges ──────────────────────────────────
    graph.set_entry_point("coordinator")
    graph.add_edge("coordinator", "analysis")
    graph.add_edge("analysis",    "coding")
    graph.add_edge("coding",      "quality")

    # ── Conditional edge after quality ───────────────────────────────
    graph.add_conditional_edges(
        "quality",
        should_continue_after_quality,
        {
            "documentation": "documentation",
            "coding":        "coding",
        },
    )

    graph.add_edge("documentation", END)

    compiled = graph.compile()
    logger.info("sdlc_workflow_compiled")
    return compiled


# Build once; reuse on every API request
sdlc_workflow = build_sdlc_workflow()
