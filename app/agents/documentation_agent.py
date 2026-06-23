"""
documentation_agent.py
----------------------
Step 4 (final) of the LLM pipeline.

Reads analysis_output, coding_output, and quality_output and produces:
  • README.md
  • Setup guide
  • API documentation
  • Usage examples
"""

from app.agents.base import BaseAgent
from app.schemas.agent import DocumentationOutput
from app.core.constants import AgentName


class DocumentationAgent(BaseAgent):
    name = AgentName.DOCUMENTATION

    SYSTEM_PROMPT = """You are an expert Technical Writer.
Write clear, comprehensive documentation that developers love.
Use proper Markdown formatting with badges, code blocks, and headers.
Include practical, copy-paste-ready code examples.
Make documentation accessible to developers of all levels."""

    async def run(self, state: dict) -> dict:
        user_requirement     = state.get("user_requirement", "")
        analysis_output      = state.get("analysis_output", {})
        coding_output        = state.get("coding_output", {})
        quality_output       = state.get("quality_output", {})

        prompt = f"""Generate comprehensive documentation for this software project.

PROJECT REQUIREMENT:
{user_requirement}

PROJECT SUMMARY:
{analysis_output.get('project_summary', '')}

ARCHITECTURE:
{analysis_output.get('architecture_overview', '')}

API ENDPOINTS:
{analysis_output.get('api_endpoints', [])}

FOLDER STRUCTURE:
{analysis_output.get('folder_structure', '')}

SETUP INSTRUCTIONS:
{coding_output.get('setup_instructions', [])}

DEPENDENCIES:
{coding_output.get('dependencies', [])}

CODE QUALITY SCORE: {quality_output.get('overall_score', 'N/A')}/10

Generate:
1. Full README.md with badges, overview, quick start, and features section
2. Detailed setup and installation guide
3. API documentation with every endpoint, request/response bodies, and status codes
4. Usage examples with practical, runnable code snippets"""

        output: DocumentationOutput = await self.llm.generate_structured(
            prompt=prompt,
            output_schema=DocumentationOutput,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.4,
        )

        self.logger.info("documentation_done", readme_chars=len(output.readme))

        state["documentation_output"] = output.model_dump()
        return state

        output: DocumentationOutput = await self.llm.generate_structured(
            prompt=prompt,
            output_schema=DocumentationOutput,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.4,
        )

        self.logger.info("documentation_done")

        state["documentation_output"] = output.model_dump()
        return state
