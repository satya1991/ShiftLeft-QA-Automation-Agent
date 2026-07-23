import json

from app.agents.base.base_agent import BaseAgent
from app.agents.qa_test_architect.parser import QATestArchitectParser
from app.agents.qa_test_architect.prompt import QA_TEST_ARCHITECT_SYSTEM_PROMPT
from app.graph.state import WorkflowState
from app.llm.factory import LLMFactory


class QATestArchitectAgent(BaseAgent):

    @property
    def agent_name(self) -> str:
        return "QATestArchitectAgent"

    def execute(self, state: WorkflowState) -> dict:
        llm = LLMFactory.create(agent_name=self.agent_name)

        user_prompt = self._build_user_prompt(state)

        raw = llm.invoke(
            system_prompt=QA_TEST_ARCHITECT_SYSTEM_PROMPT,
            user_prompt=user_prompt,
        )

        plan = QATestArchitectParser.parse(raw)

        return {
            "bdd_test_cases": [s.model_dump() for s in plan.scenarios],
            "test_plan": plan.model_dump(),
        }

    @staticmethod
    def _build_user_prompt(state: WorkflowState) -> str:
        parts: list[str] = []

        ctx = state.get("context_analysis")
        if ctx:
            parts.append(f"Context Analysis:\n{json.dumps(ctx, indent=2)}")

        contract = state.get("locator_contract")
        if contract:
            parts.append(f"Locator Contract:\n{json.dumps(contract, indent=2)}")

        feedback = (state.get("human_feedback") or "").strip()
        if feedback:
            parts.append(
                "HITL #1 — QA Lead requested changes. Rewrite the TestPlan to address "
                "these instructions. Keep using ONLY data-testid values from the "
                f"Locator Contract.\n\nRevision Instructions:\n{feedback}"
            )
            prior_plan = state.get("test_plan")
            if prior_plan:
                parts.append(
                    "Previous Test Plan (revise; do not ignore the instructions above):\n"
                    f"{json.dumps(prior_plan, indent=2)}"
                )
            elif state.get("bdd_test_cases"):
                parts.append(
                    "Previous BDD scenarios (revise; do not ignore the instructions above):\n"
                    f"{json.dumps(state.get('bdd_test_cases'), indent=2)}"
                )

        return "\n\n".join(parts) or "Design test plan based on general best practices."
