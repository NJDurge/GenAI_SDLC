"""
coding_agent.py
---------------
Step 2 of the LLM pipeline.

Reads analysis_output (requirement + design merged) and produces:
  • Project folder structure
  • Full source code files (models, schemas, services, repositories, routes)
  • pip dependencies list
  • Setup instructions
"""

from app.agents.base import BaseAgent
from app.schemas.agent import CodingOutput
from app.core.constants import AgentName


class CodingAgent(BaseAgent):
    name = AgentName.CODING

    SYSTEM_PROMPT = """You are an expert Python Software Engineer.
Write clean, production-quality code following:
  - PEP 8 style guide
  - Type hints everywhere
  - SOLID principles
  - Proper async/await usage
  - Proper error handling with custom exceptions
Generate complete, working code — not pseudocode or stubs.
Cover: models, schemas, services, repositories, and API routes."""

    async def run(self, state: dict) -> dict:
        user_requirement = state.get("user_requirement", "")
        analysis_output  = state.get("analysis_output", {})

        prompt = f"""Generate production-ready Python source code for this project.

REQUIREMENT:
{user_requirement}

ARCHITECTURE:
{analysis_output.get('architecture_overview', '')}

LOW-LEVEL DESIGN:
{analysis_output.get('low_level_design', '')}

API ENDPOINTS:
{analysis_output.get('api_endpoints', [])}

DATABASE SCHEMA:
{analysis_output.get('database_schema', [])}

RECOMMENDED FOLDER STRUCTURE:
{analysis_output.get('folder_structure', '')}

TECH STACK:
{analysis_output.get('tech_stack', [])}

Generate:
1. Complete project folder structure
2. All source code files with full content (models, schemas, repositories, services, routes)
3. Required pip packages
4. Step-by-step setup and run instructions"""

        output: CodingOutput = await self.llm.generate_structured(
            prompt=prompt,
            output_schema=CodingOutput,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.1,
        )

        self.logger.info("coding_done", files_generated=len(output.files))

        state["coding_output"] = output.model_dump()
        return state
