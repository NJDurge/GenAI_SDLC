"""
workflow.py  (routes)
---------------------
Workflow CRUD endpoints.

POST /api/v1/workflows        — start a new SDLC pipeline
GET  /api/v1/workflows        — list all workflows (paginated)
GET  /api/v1/workflows/{id}   — get one workflow with agent outputs
"""

from fastapi import APIRouter, Depends, HTTPException, status

from app.api.dependencies import get_workflow_service
from app.services.workflow_service import WorkflowService
from app.schemas.workflow import (
    WorkflowCreateRequest,
    WorkflowResponse,
    WorkflowListResponse,
)
from app.core.exceptions import WorkflowNotFoundException
import structlog

logger = structlog.get_logger(__name__)
router = APIRouter()


@router.post(
    "/workflows",
    response_model=WorkflowResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Start SDLC Workflow",
    description=(
        "Submit a requirement and run all 6 SDLC agents in sequence:\n"
        "Requirement → Design → Coding → Testing → Review → Documentation"
    ),
)
async def create_workflow(
    request: WorkflowCreateRequest,
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowResponse:
    """
    Starts a synchronous pipeline run.
    The request blocks until all agents complete (can take several minutes).
    For production-scale usage, consider moving this to a background queue.
    """
    logger.info("workflow_create_request", preview=request.user_requirement[:100])
    return await service.create_and_run_workflow(request.user_requirement)


@router.get(
    "/workflows",
    response_model=WorkflowListResponse,
    summary="List Workflows",
)
async def list_workflows(
    page: int = 1,
    page_size: int = 10,
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowListResponse:
    """Return paginated list of all workflows."""
    offset = (page - 1) * page_size
    workflows, total = await service.list_workflows(limit=page_size, offset=offset)
    return WorkflowListResponse(
        workflows=[WorkflowResponse.model_validate(w) for w in workflows],
        total=total,
        page=page,
        page_size=page_size,
    )


@router.get(
    "/workflows/{workflow_id}",
    response_model=WorkflowResponse,
    summary="Get Workflow",
)
async def get_workflow(
    workflow_id: str,
    service: WorkflowService = Depends(get_workflow_service),
) -> WorkflowResponse:
    """Return a workflow by ID including all agent execution details."""
    try:
        return await service.get_workflow(workflow_id)
    except WorkflowNotFoundException as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=exc.message)
