"""
tests/agents/test_analysis_agent.py
-------------------------------------
Detailed behavioural tests for AnalysisAgent.

AnalysisAgent merges RequirementAgent + DesignAgent (1 LLM call instead of 2).
Tests verify that the merged output contains both requirements AND design fields.
"""

import pytest
from unittest.mock import AsyncMock

from app.agents.analysis_agent import AnalysisAgent
from app.schemas.agent import AnalysisOutput
from app.core.constants import AgentName


@pytest.fixture
def sample_output() -> AnalysisOutput:
    return AnalysisOutput(
        project_summary="An e-commerce checkout service handling payment processing.",
        user_stories=[
            "As a customer, I want to pay by card, so that I can complete my order",
            "As a customer, I want to see payment confirmation, so that I know it succeeded",
        ],
        acceptance_criteria=[
            "Payment succeeds with valid Visa/Mastercard",
            "Payment fails gracefully with invalid card number",
            "Confirmation email sent on successful payment",
        ],
        functional_requirements=[
            "Accept credit card payments",
            "Validate card details before charging",
            "Send confirmation notification",
        ],
        non_functional_requirements=[
            "PCI-DSS compliance for card data",
            "Payment response time < 3 seconds",
        ],
        architecture_overview="Event-driven microservice: API â†’ PaymentService â†’ Stripe SDK â†’ DB",
        low_level_design="PaymentService calls StripeClient, persists PaymentRecord, emits PaymentCompleted event",
        database_schema=[
            {"table": "payments", "columns": ["id UUID", "amount DECIMAL", "status VARCHAR", "created_at TIMESTAMPTZ"]}
        ],
        api_endpoints=[
            {"method": "POST", "path": "/payments",      "request": "PaymentCreate", "response": "PaymentResponse"},
            {"method": "GET",  "path": "/payments/{id}", "request": "none",          "response": "PaymentResponse"},
        ],
        folder_structure="app/\n  api/\n  services/\n  models/\n  schemas/",
        tech_stack=["FastAPI", "Stripe SDK", "PostgreSQL", "SQLAlchemy Async"],
    )


@pytest.fixture
def state() -> dict:
    return {
        "workflow_id":          "wf-payment-001",
        "user_requirement":     "Build a payment processing service with Stripe integration",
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
def agent(sample_output) -> AnalysisAgent:
    mock_llm = AsyncMock()
    mock_llm.generate_structured = AsyncMock(return_value=sample_output)
    return AnalysisAgent(llm_provider=mock_llm)


class TestAnalysisAgentBehaviour:

    def test_correct_agent_name(self, agent):
        assert agent.name == AgentName.ANALYSIS

    @pytest.mark.asyncio
    async def test_output_has_requirements_keys(self, agent, state):
        result = await agent.run(state)
        output = result["analysis_output"]
        assert "project_summary"             in output
        assert "user_stories"                in output
        assert "acceptance_criteria"         in output
        assert "functional_requirements"     in output
        assert "non_functional_requirements" in output

    @pytest.mark.asyncio
    async def test_output_has_design_keys(self, agent, state):
        result = await agent.run(state)
        output = result["analysis_output"]
        assert "architecture_overview" in output
        assert "low_level_design"      in output
        assert "database_schema"       in output
        assert "api_endpoints"         in output
        assert "folder_structure"      in output
        assert "tech_stack"            in output

    @pytest.mark.asyncio
    async def test_user_stories_is_a_list(self, agent, state):
        result = await agent.run(state)
        assert isinstance(result["analysis_output"]["user_stories"], list)

    @pytest.mark.asyncio
    async def test_api_endpoints_is_a_list(self, agent, state):
        result = await agent.run(state)
        assert isinstance(result["analysis_output"]["api_endpoints"], list)

    @pytest.mark.asyncio
    async def test_requirement_appears_in_prompt(self, agent, state):
        """The full user requirement must appear in the LLM prompt."""
        await agent.run(state)
        prompt = agent.llm.generate_structured.call_args.kwargs["prompt"]
        assert "payment processing service" in prompt

    @pytest.mark.asyncio
    async def test_correct_output_schema_passed_to_llm(self, agent, state):
        """Agent must request AnalysisOutput structured output â€” not any old schema."""
        await agent.run(state)
        schema = agent.llm.generate_structured.call_args.kwargs["output_schema"]
        assert schema is AnalysisOutput

    @pytest.mark.asyncio
    async def test_original_state_keys_are_preserved(self, agent, state):
        """Running the agent must not delete unrelated state keys."""
        result = await agent.run(state)
        assert result["workflow_id"]      == "wf-payment-001"
        assert result["user_requirement"] == "Build a payment processing service with Stripe integration"
        assert result["coding_output"]    == {}

    @pytest.mark.asyncio
    async def test_output_data_matches_mock(self, agent, state):
        result = await agent.run(state)
        output = result["analysis_output"]
        assert output["project_summary"]  == "An e-commerce checkout service handling payment processing."
        assert len(output["api_endpoints"]) == 2
        assert len(output["database_schema"]) == 1

    @pytest.mark.asyncio
    async def test_single_llm_call_made(self, agent, state):
        """AnalysisAgent must make exactly 1 LLM call (not 2 like old Req+Design)."""
        await agent.run(state)
        assert agent.llm.generate_structured.call_count == 1

