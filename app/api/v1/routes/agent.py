"""
agent.py  (routes)
------------------
Endpoints for retrieving individual agent outputs.

GET /api/v1/workflows/{id}/agents             — all agents for a workflow
GET /api/v1/workflows/{id}/agents/{name}      — one specific agent output
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_workflow_service
from app.services.workflow_service import WorkflowService
from app.schemas.agent import AgentOutputResponse
from app.core.exceptions import WorkflowNotFoundException
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.get(
    "/workflows/{workflow_id}/agents",
    response_model=list[AgentOutputResponse],
    summary="Get All Agent Outputs",
    description="Returns the status and output of every agent for a workflow.",
)
async def get_all_agent_outputs(
    workflow_id: str,
    service: WorkflowService = Depends(get_workflow_service),
) -> list[AgentOutputResponse]:
    """Useful for displaying the full SDLC pipeline result to the user."""
    try:
        workflow = await service.get_workflow(workflow_id)
    except WorkflowNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' not found",
        )

    return [
        AgentOutputResponse(
            agent_name=ex.agent_name,
            workflow_id=workflow_id,
            status=ex.status,
            output=ex.output_data,
            error_message=ex.error_message,
        )
        for ex in workflow.agent_executions
    ]


@router.get(
    "/workflows/{workflow_id}/agents/{agent_name}",
    response_model=AgentOutputResponse,
    summary="Get Single Agent Output",
)
async def get_single_agent_output(
    workflow_id: str,
    agent_name: str,
    service: WorkflowService = Depends(get_workflow_service),
) -> AgentOutputResponse:
    """Return the output of one specific agent."""
    try:
        workflow = await service.get_workflow(workflow_id)
    except WorkflowNotFoundException:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Workflow '{workflow_id}' not found",
        )

    for ex in workflow.agent_executions:
        if ex.agent_name == agent_name:
            return AgentOutputResponse(
                agent_name=ex.agent_name,
                workflow_id=workflow_id,
                status=ex.status,
                output=ex.output_data,
                error_message=ex.error_message,
            )

    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Agent '{agent_name}' not found in workflow '{workflow_id}'",
    )
