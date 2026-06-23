"""
workflow_service.py
-------------------
Business logic for managing SDLC workflows.

This is the layer between the API routes and the database.
Routes call this service; this service calls repositories and LangGraph.

Responsibilities:
  1. Create workflow record in DB
  2. Invoke the LangGraph pipeline
  3. Persist agent outputs back to DB
  4. Handle errors gracefully
"""

from sqlalchemy.ext.asyncio import AsyncSession

from app.repositories.workflow_repository import WorkflowRepository
from app.repositories.agent_execution_repository import AgentExecutionRepository
from app.repositories.audit_log_repository import AuditLogRepository
from app.graph.workflow import sdlc_workflow
from app.graph.state import create_initial_state
from app.schemas.workflow import WorkflowResponse
from app.services.summary_service import SummaryService
from app.core.constants import WorkflowStatus, AgentName, AGENT_EXECUTION_ORDER
from app.core.exceptions import WorkflowNotFoundException
import structlog

logger = structlog.get_logger(__name__)


class WorkflowService:
    """Orchestrates SDLC workflow creation and execution."""

    def __init__(self, session: AsyncSession) -> None:
        self.session        = session
        self.workflow_repo  = WorkflowRepository(session)
        self.agent_repo     = AgentExecutionRepository(session)
        self.audit_repo     = AuditLogRepository(session)

    # ── Public methods ────────────────────────────────────────
    async def create_and_run_workflow(self, user_requirement: str) -> WorkflowResponse:
        """
        Entry point: create a workflow and run all 6 SDLC agents.

        Steps:
          1  Create Workflow row (status=PENDING)
          2  Create 6 AgentExecution placeholder rows
          3  Build initial LangGraph state
          4  Invoke the pipeline (awaits all 6 agents)
          5  Save agent outputs to DB
          6  Mark workflow COMPLETED (or FAILED on error)
        """
        # Step 1 ─ create workflow record
        workflow = await self.workflow_repo.create(user_requirement)
        workflow_id = workflow.id
        logger.info("workflow_created", workflow_id=workflow_id)

        await self.audit_repo.create_log(
            event_type="workflow_started",
            workflow_id=workflow_id,
            description=f"Requirement: {user_requirement[:120]}",
        )

        # Step 2 ─ mark running and create placeholder execution rows
        await self.workflow_repo.update_status(workflow_id, WorkflowStatus.RUNNING)
        for agent_name in AGENT_EXECUTION_ORDER:
            await self.agent_repo.create(workflow_id, agent_name)
        await self.session.commit()

        # Step 3 ─ build initial state
        initial_state = create_initial_state(
            workflow_id=workflow_id,
            user_requirement=user_requirement,
        )

        try:
            # Step 4 ─ run the full pipeline
            logger.info("pipeline_starting", workflow_id=workflow_id)
            final_state = await sdlc_workflow.ainvoke(initial_state)

            # Step 5 ─ persist agent outputs
            await self._save_agent_outputs(workflow_id, final_state)

            # Step 6 ─ generate Python summary (no LLM)
            summary_data = SummaryService.generate(final_state)

            # Step 7 ─ mark complete
            await self.workflow_repo.update_status(workflow_id, WorkflowStatus.COMPLETED)
            await self.audit_repo.create_log(
                event_type="workflow_completed",
                workflow_id=workflow_id,
                description="All agents completed successfully",
            )
            logger.info("pipeline_completed", workflow_id=workflow_id)

        except Exception as exc:
            summary_data = None
            error_msg = str(exc)
            logger.error("pipeline_failed", workflow_id=workflow_id, error=error_msg)
            await self.workflow_repo.update_status(
                workflow_id, WorkflowStatus.FAILED, error_message=error_msg
            )
            await self.audit_repo.create_log(
                event_type="workflow_failed",
                workflow_id=workflow_id,
                description=error_msg,
            )

        await self.session.commit()

        # Return full workflow with executions + summary
        result = await self.workflow_repo.get_with_executions(workflow_id)
        response = WorkflowResponse.model_validate(result)
        if summary_data:
            response.summary_output = summary_data
        return response

    async def get_workflow(self, workflow_id: str) -> WorkflowResponse:
        """Fetch a single workflow with all agent executions."""
        workflow = await self.workflow_repo.get_with_executions(workflow_id)
        if not workflow:
            raise WorkflowNotFoundException(f"Workflow '{workflow_id}' not found")
        return WorkflowResponse.model_validate(workflow)

    async def list_workflows(
        self, limit: int = 10, offset: int = 0
    ) -> tuple[list, int]:
        """Paginated list of all workflows plus total count."""
        workflows = await self.workflow_repo.get_all(limit=limit, offset=offset)
        total = await self.workflow_repo.count()
        return workflows, total

    # ── Private helpers ────────────────────────────────────────
    async def _save_agent_outputs(self, workflow_id: str, final_state: dict) -> None:
        """
        Write each agent's output from the LangGraph state to the DB.
        Coordinator is omitted (its execution_plan is metadata, not complex output).
        """
        output_keys = {
            AgentName.ANALYSIS:      "analysis_output",
            AgentName.CODING:        "coding_output",
            AgentName.QUALITY:       "quality_output",
            AgentName.DOCUMENTATION: "documentation_output",
        }

        executions = await self.agent_repo.get_by_workflow(workflow_id)
        executions_by_name = {e.agent_name: e for e in executions}

        for agent_name, state_key in output_keys.items():
            output_data = final_state.get(state_key, {})
            execution   = executions_by_name.get(agent_name)

            if execution and output_data:
                await self.agent_repo.complete(
                    execution_id=execution.id,
                    output_data=output_data,
                    execution_time_seconds=0.0,
                )
