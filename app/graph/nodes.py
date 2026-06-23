"""
nodes.py  (graph)
-----------------
LangGraph node functions — one per pipeline stage.

Pipeline: Coordinator → Analysis → Coding → Quality → Documentation
LLM calls: 4 total (Coordinator is Python-only, zero LLM)

All LLM agents share one LLMService instance providing:
  - Redis caching (identical prompts → zero API cost)
  - tenacity retries (exponential backoff)
  - Structured logging
"""

from app.agents.coordinator_agent import CoordinatorAgent
from app.agents.analysis_agent import AnalysisAgent
from app.agents.coding_agent import CodingAgent
from app.agents.quality_agent import QualityAgent
from app.agents.documentation_agent import DocumentationAgent
from app.services.llm.llm_service import LLMService
from app.services.llm.dial_provider import DIALProvider
from app.graph.state import WorkflowState

# One DIALProvider → wrapped by LLMService (cache + retry + logging)
# Shared across all agents — not re-created per request
_dial = DIALProvider()
_llm  = LLMService(provider=_dial)

# Agents instantiated once at module load time
_coordinator_agent   = CoordinatorAgent()
_analysis_agent      = AnalysisAgent(llm_provider=_llm)
_coding_agent        = CodingAgent(llm_provider=_llm)
_quality_agent       = QualityAgent(llm_provider=_llm)
_documentation_agent = DocumentationAgent(llm_provider=_llm)


# ── Node functions ────────────────────────────────────────
async def coordinator_node(state: WorkflowState) -> WorkflowState:
    """Python-only. Sets execution_plan and retry_count. No LLM."""
    # CoordinatorAgent handles current_agent and completed_agents internally
    return await _coordinator_agent.execute(state)


async def analysis_node(state: WorkflowState) -> WorkflowState:
    """1 LLM call: Requirement + Design merged into analysis_output."""
    state["current_agent"] = "analysis_agent"
    state = await _analysis_agent.execute(state)
    state["completed_agents"] = state.get("completed_agents", []) + ["analysis_agent"]
    return state


async def coding_node(state: WorkflowState) -> WorkflowState:
    """1 LLM call: code generation from analysis_output."""
    state["current_agent"] = "coding_agent"
    state = await _coding_agent.execute(state)
    state["completed_agents"] = state.get("completed_agents", []) + ["coding_agent"]
    return state


async def quality_node(state: WorkflowState) -> WorkflowState:
    """1 LLM call: Testing + Review merged. Sets approved flag."""
    state["current_agent"] = "quality_agent"
    state = await _quality_agent.execute(state)
    state["completed_agents"] = state.get("completed_agents", []) + ["quality_agent"]
    return state


async def documentation_node(state: WorkflowState) -> WorkflowState:
    """1 LLM call: README, API docs, setup guide, usage examples."""
    state["current_agent"] = "documentation_agent"
    state = await _documentation_agent.execute(state)
    state["completed_agents"] = state.get("completed_agents", []) + ["documentation_agent"]
    return state
