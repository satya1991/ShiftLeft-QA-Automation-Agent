import json

from app.agents.base.base_agent import BaseAgent
from app.agents.contract.parser import ContractParser
from app.agents.contract.prompt import CONTRACT_AGENT_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class ContractAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "ContractAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)

        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=CONTRACT_AGENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        contract = ContractParser.parse(raw)

        return {"locator_contract": contract.model_dump()}

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        ctx = state.get("context_analysis")
        if ctx:
            parts.append(f"Context Analysis:\n{json.dumps(ctx, indent=2)}")

        rc = state.get("retrieved_context")
        if rc:
            parts.append(f"Raw Context:\n{rc}")

        jira = state.get("jira_key")
        if jira:
            parts.append(f"Jira Key: {jira}")

        return "\n\n".join(parts) or "Generate a locator contract based on general best practices."
