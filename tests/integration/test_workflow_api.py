"""
tests/integration/test_workflow_api.py
---------------------------------------
Integration tests for the FastAPI endpoints.

These tests spin up the real FastAPI app in memory (no external server needed)
but do NOT call real databases or LLM APIs.

ASGITransport lets httpx talk to the FastAPI app directly in-process.
"""

import pytest
from httpx import AsyncClient, ASGITransport

from app.main import app


@pytest.fixture
async def client():
    """Async HTTP client wired to the FastAPI app."""
    async with AsyncClient(
        transport=ASGITransport(app=app),
        base_url="http://test",
    ) as ac:
        yield ac


# ── Health endpoint ───────────────────────────────────────────
class TestHealthEndpoint:

    @pytest.mark.asyncio
    async def test_returns_200(self, client):
        response = await client.get("/api/v1/health")
        assert response.status_code == 200

    @pytest.mark.asyncio
    async def test_response_has_required_fields(self, client):
        data = response = await client.get("/api/v1/health")
        data = response.json()

        assert data["status"] == "healthy"
        assert "version" in data
        assert "environment" in data
        assert "timestamp" in data


# ── Workflow endpoint validation ─────────────────────────────
class TestWorkflowEndpoints:

    @pytest.mark.asyncio
    async def test_create_rejects_short_requirement(self, client):
        """Requirement shorter than 10 chars should fail Pydantic validation."""
        response = await client.post(
            "/api/v1/workflows",
            json={"user_requirement": "short"},
        )
        # 422 = Unprocessable Entity (Pydantic validation error)
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_create_rejects_empty_body(self, client):
        response = await client.post("/api/v1/workflows", json={})
        assert response.status_code == 422

    @pytest.mark.asyncio
    async def test_get_nonexistent_workflow_returns_404(self, client):
        response = await client.get("/api/v1/workflows/does-not-exist")
        assert response.status_code == 404

    @pytest.mark.asyncio
    async def test_list_workflows_returns_200(self, client):
        response = await client.get("/api/v1/workflows")
        # Should return 200 even when no workflows exist yet
        assert response.status_code == 200
        data = response.json()
        assert "workflows" in data
        assert "total" in data
        assert "page" in data
