"""
router.py
---------
Main API router that combines all route modules.

All routes are prefixed with /api/v1.
Version prefix makes it easy to add /api/v2 later without breaking v1.
"""

from fastapi import APIRouter
from app.api.v1.routes import health, workflow, agent
from app.core.constants import API_V1_PREFIX

api_router = APIRouter()

# Health check endpoints
api_router.include_router(
    health.router,
    prefix=API_V1_PREFIX,
    tags=["Health"],
)

# Workflow CRUD endpoints
api_router.include_router(
    workflow.router,
    prefix=API_V1_PREFIX,
    tags=["Workflows"],
)

# Agent output endpoints
api_router.include_router(
    agent.router,
    prefix=API_V1_PREFIX,
    tags=["Agents"],
)
