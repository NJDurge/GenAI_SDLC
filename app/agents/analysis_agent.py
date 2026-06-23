"""
analysis_agent.py
-----------------
Step 1 of the LLM pipeline. Merges RequirementAgent + DesignAgent
into a single LLM call (was previously 2 calls).

Produces in one response:
  Requirements:
    • Project summary
    • User stories
    • Acceptance criteria
    • Functional requirements
    • Non-functional requirements

  Design:
    • High-level architecture overview
    • Low-level design (component interactions)
    • Database schema
    • API endpoints
    • Recommended folder structure
    • Technology stack
"""

from app.agents.base import BaseAgent
from app.schemas.agent import AnalysisOutput
from app.core.constants import AgentName


class AnalysisAgent(BaseAgent):
    name = AgentName.ANALYSIS

    SYSTEM_PROMPT = """You are a Senior Software Architect and Business Analyst with 15+ years experience.
Your job is to fully analyse a software requirement and produce:
1. A complete requirements specification
2. A complete system design

Requirements style:
  - User stories: "As a [user], I want [feature], so that [benefit]."
  - Acceptance criteria must be testable and specific
  - Separate functional from non-functional requirements clearly

Design principles:
  - Design for scalability, security, and maintainability
  - Follow separation of concerns and single responsibility
  - Recommend production-ready technology choices
  - Provide a realistic folder structure for the tech stack"""

    async def run(self, state: dict) -> dict:
        user_requirement = state.get("user_requirement", "")

        prompt = f"""Perform a full requirements analysis AND system design for the project below.
Produce both in a single structured response.

REQUIREMENT:
{user_requirement}

--- REQUIREMENTS SECTION ---
1. Project summary (1 clear paragraph)
2. At least 4 user stories in "As a... I want... So that..." format
3. At least 6 testable acceptance criteria
4. At least 5 functional requirements
5. At least 3 non-functional requirements (e.g. performance, security, scalability)

--- DESIGN SECTION ---
6. High-level architecture overview (describe the main layers and how they interact)
7. Low-level design (component responsibilities, data flow between components)
8. Database schema (table names, key columns, data types, relationships)
9. API endpoints (HTTP method, path, request body fields, response fields)
10. Recommended folder structure (file/directory tree)
11. Technology stack (languages, frameworks, libraries with brief justification)"""

        output: AnalysisOutput = await self.llm.generate_structured(
            prompt=prompt,
            output_schema=AnalysisOutput,
            system_prompt=self.SYSTEM_PROMPT,
            temperature=0.4,
        )

        self.logger.info(
            "analysis_done",
            user_stories=len(output.user_stories),
            functional_reqs=len(output.functional_requirements),
            nfrs=len(output.non_functional_requirements),
            api_endpoints=len(output.api_endpoints),
            db_tables=len(output.database_schema),
        )

        state["analysis_output"] = output.model_dump()
        return state
