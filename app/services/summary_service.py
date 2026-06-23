"""
summary_service.py
------------------
Pure Python final report generator. ZERO LLM calls. ZERO API calls.

Collects outputs from all 4 LLM agents and assembles a structured
executive summary. Called by WorkflowService after the LangGraph
pipeline completes.

Why Python instead of another LLM call?
  - All information already exists in the final state
  - Aggregation/counting is deterministic Python, not a job for an LLM
  - Eliminates 1 extra API call (cost + latency savings)
  - 100% reliable — no chance of LLM hallucination in the summary
"""

from datetime import datetime, timezone
import structlog

logger = structlog.get_logger(__name__)


class SummaryService:
    """
    Generates a structured executive summary from completed agent outputs.
    Static method — no instantiation needed, no dependencies.
    """

    @staticmethod
    def generate(final_state: dict) -> dict:
        """
        Build the final consolidated project report.

        Args:
            final_state: The completed LangGraph WorkflowState dict
        Returns:
            Structured summary dict ready for API response and DB storage
        """
        analysis_output      = final_state.get("analysis_output", {})
        coding_output        = final_state.get("coding_output", {})
        quality_output       = final_state.get("quality_output", {})
        documentation_output = final_state.get("documentation_output", {})
        workflow_id          = final_state.get("workflow_id", "")

        summary = {
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "workflow_id":  workflow_id,

            # ── Project Overview ──────────────────────────────────────
            "project_overview": analysis_output.get("project_summary", ""),

            # ── Requirements Summary ──────────────────────────────────
            "requirements_summary": {
                "user_stories_count":          len(analysis_output.get("user_stories", [])),
                "acceptance_criteria_count":   len(analysis_output.get("acceptance_criteria", [])),
                "functional_requirements":     analysis_output.get("functional_requirements", []),
                "non_functional_requirements": analysis_output.get("non_functional_requirements", []),
            },

            # ── Architecture Summary ──────────────────────────────────
            "architecture_summary": {
                "overview":         analysis_output.get("architecture_overview", ""),
                "low_level_design": analysis_output.get("low_level_design", ""),
                "tech_stack":       analysis_output.get("tech_stack", []),
                "database_tables":  len(analysis_output.get("database_schema", [])),
                "api_endpoints":    len(analysis_output.get("api_endpoints", [])),
                "folder_structure": analysis_output.get("folder_structure", ""),
            },

            # ── Code Summary ──────────────────────────────────────────
            "code_summary": {
                "files_generated":  len(coding_output.get("files", [])),
                "dependencies":     coding_output.get("dependencies", []),
                "setup_steps":      len(coding_output.get("setup_instructions", [])),
            },

            # ── Quality Summary ───────────────────────────────────────
            "quality_summary": {
                "overall_score":          quality_output.get("overall_score", 0),
                "approved":               quality_output.get("approved", False),
                "unit_test_files":        len(quality_output.get("unit_tests", [])),
                "integration_test_files": len(quality_output.get("integration_tests", [])),
                "edge_cases_count":       len(quality_output.get("edge_cases", [])),
                "security_issues":        quality_output.get("security_review", []),
                "security_issues_count":  len(quality_output.get("security_review", [])),
            },

            # ── Documentation Summary ─────────────────────────────────
            "documentation_summary": {
                "readme_generated":          bool(documentation_output.get("readme")),
                "setup_guide_generated":     bool(documentation_output.get("setup_guide")),
                "api_docs_generated":        bool(documentation_output.get("api_documentation")),
                "usage_examples_generated":  bool(documentation_output.get("usage_examples")),
            },

            # ── Recommendations ───────────────────────────────────────
            "recommendations": (
                quality_output.get("performance_recommendations", []) +
                quality_output.get("best_practices", [])
            ),

            # ── Pipeline Metadata ─────────────────────────────────────
            "execution_plan":     final_state.get("execution_plan", []),
            "completed_agents":   final_state.get("completed_agents", []),
            "pipeline_errors":    final_state.get("errors", []),
        }

        logger.info(
            "summary_generated",
            workflow_id=workflow_id,
            quality_score=quality_output.get("overall_score"),
            files_generated=len(coding_output.get("files", [])),
            api_endpoints=len(analysis_output.get("api_endpoints", [])),
        )

        return summary
