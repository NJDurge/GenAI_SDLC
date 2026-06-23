"""
tests/unit/test_agents.py
--------------------------
Unit tests for all 5 SDLC agents + SummaryService + edge function.

These tests do NOT call real LLM APIs.
LLM provider is replaced with AsyncMock returning pre-defined data.

Coverage:
  - CoordinatorAgent  (Python-only, no LLM mock needed)
  - AnalysisAgent     (Requirement + Design merged)
  - CodingAgent
  - QualityAgent      (Testing + Review merged)
  - DocumentationAgent
  - SummaryService    (Python-only, no LLM)
  - should_continue_after_quality edge function
"""

import pytest
from unittest.mock import AsyncMock

from app.agents.coordinator_agent import CoordinatorAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.coding_agent import CodingAgent
from app.agents.quality_agent import QualityAgent
from app.agents.documentation_agent import DocumentationAgent
from app.services.summary_service import SummaryService
from app.graph.edges import should_continue_after_quality
from app.schemas.agent import (
    AnalysisOutput,
    CodingOutput,
    QualityOutput,
    DocumentationOutput,
)
from app.core.constants import AgentName
from app.core.exceptions import AgentExecutionException


# â”€â”€ Shared fixtures â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
@pytest.fixture
def base_state() -> dict:
    """Minimal WorkflowState matching the new 5-agent architecture."""
    return {
        "workflow_id":          "test-wf-001",
        "user_requirement":     "Build a Todo API using FastAPI with CRUD operations.",
        "execution_plan":       [],
        "retry_count":          0,
        "analysis_output":      {},
        "coding_output":        {},
        "quality_output":       {},
        "documentation_output": {},
        "current_agent":        "",
        "errors":               [],
        "completed_agents":     [],
    }


@pytest.fixture
def mock_analysis_output() -> AnalysisOutput:
    return AnalysisOutput(
        project_summary="A simple CRUD Todo API built with FastAPI.",
        user_stories=[
            "As a user, I want to create a todo, so that I can track tasks",
            "As a user, I want to list todos, so that I can see all my tasks",
            "As a user, I want to delete a todo, so that I can remove completed tasks",
            "As a user, I want to update a todo, so that I can change task details",
        ],
        acceptance_criteria=[
            "POST /todos returns 201 with the created todo",
            "GET /todos returns a list of all todos",
            "DELETE /todos/{id} returns 204 and removes the todo",
            "PUT /todos/{id} returns 200 with updated data",
            "Invalid input returns 422 with error details",
            "Non-existent ID returns 404",
        ],
        functional_requirements=[
            "Create todo with title and optional description",
            "List all todos with pagination support",
            "Delete todo by ID",
            "Update todo title or description",
            "Mark todo as complete",
        ],
        non_functional_requirements=[
            "API response time < 200ms for all CRUD operations",
            "Authentication required for all endpoints",
            "PostgreSQL for persistent storage",
        ],
        architecture_overview="Three-layer REST API: Routes â†’ Services â†’ Repositories â†’ PostgreSQL",
        low_level_design="TodoService calls TodoRepository which wraps SQLAlchemy async session",
        database_schema=[
            {"table": "todos", "columns": ["id UUID PK", "title TEXT", "completed BOOL", "created_at TIMESTAMPTZ"]}
        ],
        api_endpoints=[
            {"method": "POST",   "path": "/todos",      "request": "TodoCreate", "response": "TodoResponse"},
            {"method": "GET",    "path": "/todos",      "request": "none",       "response": "list[TodoResponse]"},
            {"method": "DELETE", "path": "/todos/{id}", "request": "none",       "response": "204"},
        ],
        folder_structure="app/\n  models/\n  schemas/\n  services/\n  repositories/\n  api/",
        tech_stack=["FastAPI", "SQLAlchemy Async", "PostgreSQL", "Pydantic v2", "pytest"],
    )


@pytest.fixture
def mock_coding_output() -> CodingOutput:
    return CodingOutput(
        project_structure="app/\n  main.py\n  models/todo.py\n  schemas/todo.py",
        files=[
            {"filename": "app/main.py",         "content": "from fastapi import FastAPI\napp = FastAPI()"},
            {"filename": "app/models/todo.py",   "content": "from sqlalchemy import Column, String\nclass Todo: pass"},
            {"filename": "app/schemas/todo.py",  "content": "from pydantic import BaseModel\nclass TodoCreate(BaseModel): title: str"},
        ],
        dependencies=["fastapi", "uvicorn", "sqlalchemy[asyncio]", "asyncpg", "pydantic"],
        setup_instructions=[
            "pip install fastapi uvicorn sqlalchemy asyncpg pydantic",
            "alembic upgrade head",
            "uvicorn app.main:app --reload",
        ],
    )


@pytest.fixture
def mock_quality_output() -> QualityOutput:
    return QualityOutput(
        unit_tests=[
            {"filename": "tests/unit/test_todo_service.py",
             "content": "import pytest\nasync def test_create_todo(): pass"},
        ],
        integration_tests=[
            {"filename": "tests/integration/test_todo_api.py",
             "content": "import pytest\nasync def test_post_todo(): pass"},
        ],
        edge_cases=[
            "Empty title should return 422",
            "Duplicate todo ID should return 409",
            "Non-existent ID should return 404",
        ],
        overall_score=8,
        security_review=[],
        code_review_feedback=[
            {"severity": "low", "description": "Add docstrings to service methods"}
        ],
        performance_recommendations=["Add database index on todos.created_at"],
        best_practices=["Use type hints", "Add dependency injection"],
        approved=True,
    )


@pytest.fixture
def mock_documentation_output() -> DocumentationOutput:
    return DocumentationOutput(
        readme="# Todo API\n\nA CRUD API built with FastAPI.\n\n## Quick Start\n```bash\nuvicorn app.main:app\n```",
        setup_guide="## Setup\n1. `pip install -r requirements.txt`\n2. `alembic upgrade head`\n3. `uvicorn app.main:app --reload`",
        api_documentation="## POST /todos\nCreate a new todo.\n\n**Request:** `{title: string}`\n**Response:** `201 Created`",
        usage_examples="```python\nimport httpx\nr = httpx.post('/todos', json={'title': 'Buy milk'})\n```",
    )


# â”€â”€ CoordinatorAgent tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestCoordinatorAgent:
    """CoordinatorAgent is Python-only. No LLM mock needed."""

    @pytest.fixture
    def agent(self) -> CoordinatorAgent:
        return CoordinatorAgent()

    def test_agent_has_correct_name(self, agent):
        assert agent.name == AgentName.COORDINATOR

    @pytest.mark.asyncio
    async def test_sets_execution_plan(self, agent, base_state):
        result = await agent.execute(base_state)
        assert isinstance(result["execution_plan"], list)
        assert len(result["execution_plan"]) == 5

    @pytest.mark.asyncio
    async def test_initialises_retry_count_to_zero(self, agent, base_state):
        result = await agent.execute(base_state)
        assert result["retry_count"] == 0

    @pytest.mark.asyncio
    async def test_marks_itself_in_completed_agents(self, agent, base_state):
        result = await agent.execute(base_state)
        assert AgentName.COORDINATOR in result["completed_agents"]

    @pytest.mark.asyncio
    async def test_does_not_overwrite_existing_completed_agents(self, agent, base_state):
        base_state["completed_agents"] = ["some_previous_agent"]
        result = await agent.execute(base_state)
        assert "some_previous_agent" in result["completed_agents"]
        assert AgentName.COORDINATOR in result["completed_agents"]

    @pytest.mark.asyncio
    async def test_preserves_workflow_id(self, agent, base_state):
        result = await agent.execute(base_state)
        assert result["workflow_id"] == "test-wf-001"


# â”€â”€ AnalysisAgent tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestAnalysisAgent:

    @pytest.fixture
    def agent(self, mock_analysis_output) -> AnalysisAgent:
        mock_llm = AsyncMock()
        mock_llm.generate_structured = AsyncMock(return_value=mock_analysis_output)
        return AnalysisAgent(llm_provider=mock_llm)

    def test_agent_has_correct_name(self, agent):
        assert agent.name == AgentName.ANALYSIS

    @pytest.mark.asyncio
    async def test_run_adds_analysis_output_to_state(self, agent, base_state):
        result = await agent.run(base_state)
        assert "analysis_output" in result

    @pytest.mark.asyncio
    async def test_analysis_output_has_requirements_fields(self, agent, base_state):
        result = await agent.run(base_state)
        output = result["analysis_output"]
        assert "project_summary"             in output
        assert "user_stories"                in output
        assert "acceptance_criteria"         in output
        assert "functional_requirements"     in output
        assert "non_functional_requirements" in output

    @pytest.mark.asyncio
    async def test_analysis_output_has_design_fields(self, agent, base_state):
        result = await agent.run(base_state)
        output = result["analysis_output"]
        assert "architecture_overview" in output
        assert "low_level_design"      in output
        assert "database_schema"       in output
        assert "api_endpoints"         in output
        assert "folder_structure"      in output
        assert "tech_stack"            in output

    @pytest.mark.asyncio
    async def test_user_requirement_appears_in_prompt(self, agent, base_state):
        await agent.run(base_state)
        prompt = agent.llm.generate_structured.call_args.kwargs["prompt"]
        assert "Todo API" in prompt

    @pytest.mark.asyncio
    async def test_correct_output_schema_used(self, agent, base_state):
        await agent.run(base_state)
        schema = agent.llm.generate_structured.call_args.kwargs["output_schema"]
        assert schema is AnalysisOutput

    @pytest.mark.asyncio
    async def test_execute_wraps_llm_error_as_agent_exception(self, base_state):
        mock_llm = AsyncMock()
        mock_llm.generate_structured = AsyncMock(side_effect=Exception("LLM down"))
        agent = AnalysisAgent(llm_provider=mock_llm)
        with pytest.raises(AgentExecutionException) as exc_info:
            await agent.execute(base_state)
        assert AgentName.ANALYSIS in exc_info.value.message


# â”€â”€ CodingAgent tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestCodingAgent:

    @pytest.fixture
    def state_with_analysis(self, base_state, mock_analysis_output) -> dict:
        base_state["analysis_output"] = mock_analysis_output.model_dump()
        return base_state

    @pytest.fixture
    def agent(self, mock_coding_output) -> CodingAgent:
        mock_llm = AsyncMock()
        mock_llm.generate_structured = AsyncMock(return_value=mock_coding_output)
        return CodingAgent(llm_provider=mock_llm)

    def test_agent_has_correct_name(self, agent):
        assert agent.name == AgentName.CODING

    @pytest.mark.asyncio
    async def test_run_adds_coding_output_to_state(self, agent, state_with_analysis):
        result = await agent.run(state_with_analysis)
        assert "coding_output" in result

    @pytest.mark.asyncio
    async def test_coding_output_has_required_fields(self, agent, state_with_analysis):
        result = await agent.run(state_with_analysis)
        output = result["coding_output"]
        assert "project_structure"  in output
        assert "files"              in output
        assert "dependencies"       in output
        assert "setup_instructions" in output

    @pytest.mark.asyncio
    async def test_prompt_includes_architecture_from_analysis(self, agent, state_with_analysis):
        await agent.run(state_with_analysis)
        prompt = agent.llm.generate_structured.call_args.kwargs["prompt"]
        assert "Three-layer REST API" in prompt

    @pytest.mark.asyncio
    async def test_correct_output_schema_used(self, agent, state_with_analysis):
        await agent.run(state_with_analysis)
        schema = agent.llm.generate_structured.call_args.kwargs["output_schema"]
        assert schema is CodingOutput


# â”€â”€ QualityAgent tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestQualityAgent:

    @pytest.fixture
    def state_with_analysis_and_coding(self, base_state, mock_analysis_output, mock_coding_output) -> dict:
        base_state["analysis_output"] = mock_analysis_output.model_dump()
        base_state["coding_output"]   = mock_coding_output.model_dump()
        return base_state

    @pytest.fixture
    def agent(self, mock_quality_output) -> QualityAgent:
        mock_llm = AsyncMock()
        mock_llm.generate_structured = AsyncMock(return_value=mock_quality_output)
        return QualityAgent(llm_provider=mock_llm)

    def test_agent_has_correct_name(self, agent):
        assert agent.name == AgentName.QUALITY

    @pytest.mark.asyncio
    async def test_run_adds_quality_output_to_state(self, agent, state_with_analysis_and_coding):
        result = await agent.run(state_with_analysis_and_coding)
        assert "quality_output" in result

    @pytest.mark.asyncio
    async def test_quality_output_has_testing_fields(self, agent, state_with_analysis_and_coding):
        result = await agent.run(state_with_analysis_and_coding)
        output = result["quality_output"]
        assert "unit_tests"        in output
        assert "integration_tests" in output
        assert "edge_cases"        in output

    @pytest.mark.asyncio
    async def test_quality_output_has_review_fields(self, agent, state_with_analysis_and_coding):
        result = await agent.run(state_with_analysis_and_coding)
        output = result["quality_output"]
        assert "overall_score"               in output
        assert "security_review"             in output
        assert "code_review_feedback"        in output
        assert "performance_recommendations" in output
        assert "best_practices"              in output
        assert "approved"                    in output

    @pytest.mark.asyncio
    async def test_approved_when_score_is_high(self, agent, state_with_analysis_and_coding):
        result = await agent.run(state_with_analysis_and_coding)
        assert result["quality_output"]["approved"] is True
        assert result["quality_output"]["overall_score"] == 8

    @pytest.mark.asyncio
    async def test_correct_output_schema_used(self, agent, state_with_analysis_and_coding):
        await agent.run(state_with_analysis_and_coding)
        schema = agent.llm.generate_structured.call_args.kwargs["output_schema"]
        assert schema is QualityOutput


# â”€â”€ DocumentationAgent tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestDocumentationAgent:

    @pytest.fixture
    def full_state(self, base_state, mock_analysis_output, mock_coding_output, mock_quality_output) -> dict:
        base_state["analysis_output"] = mock_analysis_output.model_dump()
        base_state["coding_output"]   = mock_coding_output.model_dump()
        base_state["quality_output"]  = mock_quality_output.model_dump()
        return base_state

    @pytest.fixture
    def agent(self, mock_documentation_output) -> DocumentationAgent:
        mock_llm = AsyncMock()
        mock_llm.generate_structured = AsyncMock(return_value=mock_documentation_output)
        return DocumentationAgent(llm_provider=mock_llm)

    def test_agent_has_correct_name(self, agent):
        assert agent.name == AgentName.DOCUMENTATION

    @pytest.mark.asyncio
    async def test_run_adds_documentation_output_to_state(self, agent, full_state):
        result = await agent.run(full_state)
        assert "documentation_output" in result

    @pytest.mark.asyncio
    async def test_documentation_output_has_all_fields(self, agent, full_state):
        result = await agent.run(full_state)
        output = result["documentation_output"]
        assert "readme"            in output
        assert "setup_guide"       in output
        assert "api_documentation" in output
        assert "usage_examples"    in output

    @pytest.mark.asyncio
    async def test_prompt_uses_analysis_project_summary(self, agent, full_state):
        await agent.run(full_state)
        prompt = agent.llm.generate_structured.call_args.kwargs["prompt"]
        assert "A simple CRUD Todo API" in prompt

    @pytest.mark.asyncio
    async def test_prompt_uses_quality_score(self, agent, full_state):
        await agent.run(full_state)
        prompt = agent.llm.generate_structured.call_args.kwargs["prompt"]
        assert "8" in prompt  # quality score from mock_quality_output


# â”€â”€ SummaryService tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestSummaryService:
    """SummaryService is pure Python â€” no LLM, no mocks needed."""

    @pytest.fixture
    def complete_state(self, mock_analysis_output, mock_coding_output, mock_quality_output, mock_documentation_output) -> dict:
        return {
            "workflow_id":          "wf-summary-test",
            "user_requirement":     "Build a Todo API",
            "execution_plan":       ["Step 1", "Step 2", "Step 3", "Step 4", "Step 5"],
            "retry_count":          0,
            "analysis_output":      mock_analysis_output.model_dump(),
            "coding_output":        mock_coding_output.model_dump(),
            "quality_output":       mock_quality_output.model_dump(),
            "documentation_output": mock_documentation_output.model_dump(),
            "current_agent":        "documentation_agent",
            "errors":               [],
            "completed_agents":     [
                "coordinator_agent", "analysis_agent",
                "coding_agent", "quality_agent", "documentation_agent",
            ],
        }

    def test_returns_a_dict(self, complete_state):
        result = SummaryService.generate(complete_state)
        assert isinstance(result, dict)

    def test_contains_all_top_level_sections(self, complete_state):
        result = SummaryService.generate(complete_state)
        expected = [
            "project_overview", "requirements_summary", "architecture_summary",
            "code_summary", "quality_summary", "documentation_summary",
            "recommendations", "execution_plan", "completed_agents",
        ]
        for key in expected:
            assert key in result, f"Missing section: {key}"

    def test_project_overview_matches_analysis_summary(self, complete_state):
        result = SummaryService.generate(complete_state)
        assert result["project_overview"] == "A simple CRUD Todo API built with FastAPI."

    def test_requirements_summary_counts_correctly(self, complete_state):
        result = SummaryService.generate(complete_state)
        req = result["requirements_summary"]
        assert req["user_stories_count"]       == 4
        assert req["acceptance_criteria_count"] == 6

    def test_architecture_summary_endpoint_count(self, complete_state):
        result = SummaryService.generate(complete_state)
        assert result["architecture_summary"]["api_endpoints"] == 3
        assert result["architecture_summary"]["database_tables"] == 1

    def test_code_summary_file_count(self, complete_state):
        result = SummaryService.generate(complete_state)
        assert result["code_summary"]["files_generated"] == 3

    def test_quality_summary_score_and_approval(self, complete_state):
        result = SummaryService.generate(complete_state)
        qs = result["quality_summary"]
        assert qs["overall_score"]          == 8
        assert qs["approved"]               is True
        assert qs["unit_test_files"]        == 1
        assert qs["integration_test_files"] == 1
        assert qs["security_issues_count"]  == 0

    def test_documentation_summary_flags_all_generated(self, complete_state):
        result = SummaryService.generate(complete_state)
        ds = result["documentation_summary"]
        assert ds["readme_generated"]          is True
        assert ds["setup_guide_generated"]     is True
        assert ds["api_docs_generated"]        is True
        assert ds["usage_examples_generated"]  is True

    def test_recommendations_combines_perf_and_best_practices(self, complete_state):
        result = SummaryService.generate(complete_state)
        recs = result["recommendations"]
        assert "Add database index on todos.created_at" in recs
        assert "Use type hints" in recs

    def test_handles_empty_state_gracefully(self):
        """SummaryService must not crash on missing keys."""
        result = SummaryService.generate({})
        assert result["project_overview"]        == ""
        assert result["code_summary"]["files_generated"] == 0


# â”€â”€ Edge function tests â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€â”€
class TestShouldContinueAfterQuality:

    def test_proceeds_to_documentation_when_approved(self):
        state = {
            "quality_output":    {"approved": True, "overall_score": 8},
            "completed_agents":  ["coordinator_agent", "analysis_agent", "coding_agent", "quality_agent"],
        }
        assert should_continue_after_quality(state) == "documentation"

    def test_loops_to_coding_when_not_approved_first_attempt(self):
        state = {
            "quality_output":    {"approved": False, "overall_score": 5},
            "completed_agents":  ["coordinator_agent", "analysis_agent", "coding_agent", "quality_agent"],
        }
        assert should_continue_after_quality(state) == "coding"

    def test_forces_documentation_after_two_coding_attempts(self):
        state = {
            "quality_output":    {"approved": False, "overall_score": 5},
            "completed_agents":  [
                "coordinator_agent", "analysis_agent",
                "coding_agent",      # attempt 1
                "quality_agent",
                "coding_agent",      # attempt 2
                "quality_agent",
            ],
        }
        assert should_continue_after_quality(state) == "documentation"

    def test_proceeds_when_score_equals_threshold(self):
        state = {
            "quality_output":    {"approved": True, "overall_score": 7},
            "completed_agents":  [],
        }
        assert should_continue_after_quality(state) == "documentation"

    def test_loops_when_score_below_threshold_even_if_approved(self):
        state = {
            "quality_output":    {"approved": True, "overall_score": 6},
            "completed_agents":  [],
        }
        assert should_continue_after_quality(state) == "coding"

    def test_handles_missing_quality_output_gracefully(self):
        state = {"quality_output": {}, "completed_agents": []}
        # No output = not approved, score = 0, first attempt â†’ coding
        assert should_continue_after_quality(state) == "coding"



