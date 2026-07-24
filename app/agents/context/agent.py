from app.agents.base.base_agent import BaseAgent
from app.agents.context.parser import ContextParser
from app.agents.context.prompt import CONTEXT_AGENT_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class ContextAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "ContextAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)
        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=CONTEXT_AGENT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        analysis, contract = ContextParser.parse_bundle(raw)

        return {
            "context_analysis": analysis.model_dump(),
            "locator_contract": contract.model_dump(),
        }

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        if state.get("user_prompt"):
            parts.append(f"User Instructions:\n{state['user_prompt']}")

        ctx = state.get("retrieved_context")
        if ctx:
            parts.append(f"Retrieved Context:\n{ctx}")

        jira_key = state.get("jira_key")
        if jira_key:
            parts.append(f"Jira Key: {jira_key}")

        if not parts:
            parts.append("No context provided. Analyse based on general best practices.")

        parts.append(
            "Produce BOTH context_analysis and locator_contract in a single JSON object. "
            "The locator_contract.pages array must not be empty when UI screens exist."
        )

        return "\n\n".join(parts)
