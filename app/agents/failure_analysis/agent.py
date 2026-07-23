import json

from app.agents.base.base_agent import BaseAgent
from app.agents.failure_analysis.parser import FailureAnalysisParser
from app.agents.failure_analysis.prompt import FAILURE_ANALYSIS_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class FailureAnalysisAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "FailureAnalysisAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)
        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=FAILURE_ANALYSIS_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        analysis = FailureAnalysisParser.parse(raw)
        return {"failure_analysis": analysis.model_dump()}

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        report = state.get("validation_report")
        if report:
            parts.append(f"Validation Report:\n{json.dumps(report, indent=2)}")

        code = state.get("automation_code")
        if code:
            parts.append(f"Automation Code:\n{json.dumps(code, indent=2)}")

        contract = state.get("locator_contract")
        if contract:
            parts.append(f"Locator Contract:\n{json.dumps(contract, indent=2)}")

        plan = state.get("test_plan")
        if plan:
            parts.append(f"Test Plan:\n{json.dumps(plan, indent=2)}")

        return "\n\n".join(parts) or "Analyse failures based on available context."
