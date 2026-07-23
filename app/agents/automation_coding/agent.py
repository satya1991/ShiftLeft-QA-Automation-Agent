import json

from app.agents.base.base_agent import BaseAgent
from app.agents.automation_coding.parser import AutomationCodingParser
from app.agents.automation_coding.prompt import AUTOMATION_CODING_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class AutomationCodingAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "AutomationCodingAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)
        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=AUTOMATION_CODING_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        code = AutomationCodingParser.parse(raw)
        return {"automation_code": code.model_dump()}

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        contract = state.get("locator_contract")
        if contract:
            parts.append(f"Locator Contract (Contract Agent JSON):\n{json.dumps(contract, indent=2)}")

        plan = state.get("test_plan")
        if plan:
            parts.append(
                f"QA Test Architect Plan (BDD + Playwright automation_test_cases):\n"
                f"{json.dumps(plan, indent=2)}"
            )

        bdd = state.get("bdd_test_cases")
        if bdd and not plan:
            parts.append(f"BDD Scenarios:\n{json.dumps(bdd, indent=2)}")

        guidelines = state.get("dev_guidelines")
        if guidelines:
            parts.append(f"Developer Guidelines (Technical Lead):\n{json.dumps(guidelines, indent=2)}")

        feedback = state.get("human_feedback")
        if feedback:
            parts.append(f"Human Feedback:\n{feedback}")

        return "\n\n".join(parts) or "Generate Playwright tests based on general best practices."
