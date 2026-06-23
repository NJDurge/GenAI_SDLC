"""
quality_agent.py
----------------
Step 3 of the LLM pipeline. Merges TestingAgent + ReviewAgent
into a single LLM call (was previously 2 calls).

Produces in one response:
  Testing:
    • Unit test files (complete, runnable pytest code)
    • Integration test files
    • Edge cases identified

  Review:
    • Overall quality score (1–10)
    • Security review (OWASP Top 10)
    • Code review feedback with severity levels
    • Performance recommendations
    • Best practice suggestions
    • Approval decision (score ≥ 7 + no critical security issues)

The approval decision drives the LangGraph conditional edge:
  approved=True  → proceed to DocumentationAgent
  approved=False → loop back to CodingAgent (max 2 retries)
"""

from app.agents.base import BaseAgent
from app.schemas.agent import QualityOutput
from app.core.constants import AgentName


class QualityAgent(BaseAgent):
    name = AgentName.QUALITY

    SYSTEM_PROMPT = """You are a Senior QA Engineer and Code Reviewer with deep security expertise.

Testing responsibilities:
  - Write complete, runnable pytest tests (not stubs or pseudocode)
  - Cover happy paths, edge cases, error cases, and boundary conditions
  - Include fixtures, mocks, and proper test isolation
  - Integration tests should test real component interactions

Review responsibilities:
  - Score code quality honestly from 1 (terrible) to 10 (excellent)
  - Check OWASP Top 10 vulnerabilities: injection, auth, XSS, IDOR, etc.
  - Identify performance bottlenecks (N+1 queries, missing indexes, sync I/O)
  - Suggest best practices (SOLID, DRY, proper error handling, type hints)
  - Approve ONLY if score ≥ 7 AND no critical security issues exist"""

    async def run(self, state: dict) -> dict:
        analysis_output = state.get("analysis_output", {})
        coding_output   = state.get("coding_output", {})

        # Limit to first 4 files to stay within the LLM context window
        files = coding_output.get("files", [])[:4]
        code_sections = ""
        for f in files:
            code_sections += f"\n\n--- {f.get('filename', 'unknown')} ---\n"
            code_sections += f.get("content", "(no content)")

        acceptance_criteria = "\n".join(
            f"  - {c}" for c in analysis_output.get("acceptance_criteria", [])
        )
        all_filenames = "\n".join(
            f"  - {f.get('filename', '')}"
            for f in coding_output.get("files", [])
        )

        prompt = f"""Perform comprehensive testing AND code review for this project.
Produce both testing artifacts and review feedback in a single structured response.

ACCEPTANCE CRITERIA TO TEST:
{acceptance_criteria}

ALL SOURCE FILES (showing first 4 with full content):
{all_filenames}

CODE TO REVIEW:
{code_sections}

--- TESTING SECTION ---
1. Unit test files — complete pytest code, one file per feature/module
   Each file: filename + full test content with imports, fixtures, test functions
2. Integration test files — complete pytest code testing component interactions
   Each file: filename + full test content
3. Edge cases — list specific edge cases you identified and covered

--- REVIEW SECTION ---
4. Overall quality score (integer 1–10)
5. Security review — list any OWASP Top 10 issues found (empty list if none)
6. Code review feedback — each item: severity (critical/high/medium/low) + description
7. Performance recommendations — specific actionable improvements
8. Best practice suggestions — specific improvements for maintainability
9. Approval decision — approve=true only if score ≥ 7 AND security_review is empty or has no critical issues"""

        output: QualityOutput = await self.llm.generate_structured(
            prompt=prompt,
            output_schema=QualityOutput,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.2,
        )

        self.logger.info(
            "quality_done",
            score=output.overall_score,
            approved=output.approved,
            unit_test_files=len(output.unit_tests),
            integration_test_files=len(output.integration_tests),
            edge_cases=len(output.edge_cases),
            security_issues=len(output.security_review),
        )

        state["quality_output"] = output.model_dump()
        return state
