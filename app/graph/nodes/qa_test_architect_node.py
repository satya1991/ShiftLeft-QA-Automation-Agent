from app.agents.qa_test_architect.agent import QATestArchitectAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class QATestArchitectNode(BaseNode):

    def __init__(self) -> None:
        self._agent = QATestArchitectAgent()

    @property
    def node_name(self) -> str:
        return GraphNodes.QA_TEST_ARCHITECT

    @property
    def jira_stage_message(self) -> str:
        return (
            "[Shift-Left QA] QA Test Architect Agent completed: BDD, automation strategy, "
            "and Playwright automation test cases designed from the Contract Agent JSON. "
            "Awaiting QA/Product approval."
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)

        return {
            **result,
            "current_node": GraphNodes.QA_TEST_ARCHITECT,
            "execution_status": WorkflowStatus.AWAITING_REVIEW,
        }
