"""
agent.py (schemas)
------------------
Pydantic output schemas for the 4 SDLC agents.

5-agent pipeline (4 LLM calls + 1 Python-only coordinator):
  Coordinator  → no LLM, pure Python
  Analysis     → 1 LLM call  (Requirement + Design merged)
  Coding       → 1 LLM call
  Quality      → 1 LLM call  (Testing + Review merged)
  Documentation→ 1 LLM call

Summary is produced by SummaryService (Python, zero LLM).
"""

from typing import Any
from pydantic import BaseModel, Field


# ── 1. Analysis Agent output (Requirement + Design merged) ────────────────
class AnalysisOutput(BaseModel):
    # Requirements section
    project_summary:             str        = Field(description="One-paragraph project overview")
    user_stories:                list[str]  = Field(description="User stories: 'As a... I want... So that...'")
    acceptance_criteria:         list[str]  = Field(description="Testable acceptance criteria")
    functional_requirements:     list[str]  = Field(description="Functional requirements list")
    non_functional_requirements: list[str]  = Field(description="NFRs: performance, security, scalability")
    # Design section
    architecture_overview:       str        = Field(description="High-level architecture description")
    low_level_design:            str        = Field(description="Component interactions and data flow")
    database_schema:             list[dict] = Field(description="Tables with columns and relationships")
    api_endpoints:               list[dict] = Field(description="Endpoints: method, path, request, response")
    folder_structure:            str        = Field(description="Recommended project folder/file tree")
    tech_stack:                  list[str]  = Field(description="Recommended libraries and tools")


# ── 2. Coding Agent output ────────────────────────────────────────────────
class CodingOutput(BaseModel):
    project_structure:  str        = Field(description="Folder/file tree as a string")
    files:              list[dict] = Field(description="Each: {filename, content}")
    dependencies:       list[str]  = Field(description="pip packages required")
    setup_instructions: list[str]  = Field(description="Step-by-step setup guide")


# ── 3. Quality Agent output (Testing + Review merged) ────────────────────
class QualityOutput(BaseModel):
    # Testing
    unit_tests:                  list[dict] = Field(description="Each: {filename, content} — complete pytest unit tests")
    integration_tests:           list[dict] = Field(description="Each: {filename, content} — complete integration tests")
    edge_cases:                  list[str]  = Field(description="Edge cases identified and covered")
    # Review
    overall_score:               int        = Field(ge=1, le=10, description="Code quality score 1–10")
    security_review:             list[str]  = Field(description="Security issues found (OWASP Top 10)")
    code_review_feedback:        list[dict] = Field(description="Each: {severity, description}")
    performance_recommendations: list[str]  = Field(description="Performance improvement suggestions")
    best_practices:              list[str]  = Field(description="Best practice recommendations")
    approved:                    bool       = Field(description="True if score ≥ 7 and no critical security issues")


# ── 4. Documentation Agent output ────────────────────────────────────────
class DocumentationOutput(BaseModel):
    readme:            str = Field(description="Full README.md in Markdown")
    setup_guide:       str = Field(description="Detailed setup and installation guide")
    api_documentation: str = Field(description="API docs with request/response examples in Markdown")
    usage_examples:    str = Field(description="Practical code examples showing how to use the API")


# ── Generic API wrapper ───────────────────────────────────────────────────
class AgentOutputResponse(BaseModel):
    """Wraps any agent's output for the API response."""
    agent_name:    str
    workflow_id:   str
    status:        str
    output:        dict[str, Any] | None = None
    error_message: str | None = None
