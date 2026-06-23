"""
coordinator_agent.py
--------------------
Workflow orchestration layer — Python only, ZERO LLM calls.

Responsibilities:
  - Initialize workflow execution plan
  - Set retry counter to 0
  - Log workflow start with context
  - Prepare state for the first LLM agent (AnalysisAgent)

Does NOT:
  - Call EPAM DIAL or any LLM
  - Make HTTP requests
  - Access the database (that's workflow_service.py's job)
"""

from app.core.constants import AgentName
import structlog

logger = structlog.get_logger(__name__)


class CoordinatorAgent:
    """
    Pure-Python workflow coordinator. No LLM dependency.

    Does not extend BaseAgent because it has no need for an LLM provider.
    It simply initializes state so that downstream LLM agents have a
    clean, predictable starting point.
    """

    name = AgentName.COORDINATOR

    EXECUTION_PLAN: list[str] = [
        "Step 1 — Analysis:       Requirement gathering + System design  (1 LLM call)",
        "Step 2 — Coding:         Code generation from analysis output   (1 LLM call)",
        "Step 3 — Quality:        Testing + Code review                  (1 LLM call)",
        "Step 4 — Documentation:  README, API docs, usage examples       (1 LLM call)",
        "Step 5 — Summary:        Consolidated project report            (Python, no LLM)",
    ]

    def __init__(self) -> None:
        self.logger = structlog.get_logger(self.__class__.__name__)

    async def execute(self, state: dict) -> dict:
        """
        Initialize workflow state. Called as the first LangGraph node.

        Sets execution_plan and retry_count, then marks itself complete.
        """
        workflow_id = state.get("workflow_id", "unknown")
        requirement = state.get("user_requirement", "")

        self.logger.info(
            "coordinator_starting",
            workflow_id=workflow_id,
            requirement_preview=requirement[:80],
            llm_calls_planned=4,
        )

        state["execution_plan"]   = self.EXECUTION_PLAN
        state["retry_count"]      = 0
        state["current_agent"]    = self.name
        state["errors"]           = state.get("errors", [])
        state["completed_agents"] = state.get("completed_agents", []) + [self.name]

        self.logger.info(
            "coordinator_done",
            workflow_id=workflow_id,
            pipeline_steps=len(self.EXECUTION_PLAN),
        )
        return state
