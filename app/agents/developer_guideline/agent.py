import json

from app.agents.base.base_agent import BaseAgent
from app.agents.developer_guideline.parser import DeveloperGuidelineParser
from app.agents.developer_guideline.prompt import DEVELOPER_GUIDELINE_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class DeveloperGuidelineAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "DeveloperGuidelineAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)
        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=DEVELOPER_GUIDELINE_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        guidelines = DeveloperGuidelineParser.parse(raw)
        return {"dev_guidelines": guidelines.model_dump()}

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        ctx = state.get("context_analysis")
        if ctx:
            parts.append(f"Context Analysis:\n{json.dumps(ctx, indent=2)}")

        contract = state.get("locator_contract")
        if contract:
            parts.append(f"Locator Contract (from Contract Agent):\n{json.dumps(contract, indent=2)}")

        plan = state.get("test_plan")
        if plan:
            parts.append(f"Test Plan + Automation Test Cases (from QA Test Architect):\n{json.dumps(plan, indent=2)}")

        bdd = state.get("bdd_test_cases")
        if bdd and not plan:
            parts.append(f"BDD Scenarios:\n{json.dumps(bdd, indent=2)}")

        failure = state.get("failure_analysis")
        if failure:
            parts.append(
                "FAILURE ANALYSIS (tests failed — revise guidelines for developer bug fix):\n"
                f"{json.dumps(failure, indent=2)}"
            )

        report = state.get("validation_report")
        if report and failure:
            parts.append(f"Validation Report:\n{json.dumps(report, indent=2)}")

        return "\n\n".join(parts) or "Generate developer guidelines based on general best practices."
