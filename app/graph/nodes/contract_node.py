from app.agents.contract.agent import ContractAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class ContractNode(BaseNode):

    def __init__(self) -> None:
        self._agent = ContractAgent()

    @property
    def node_name(self) -> str:
        return GraphNodes.CONTRACT

    @property
    def jira_stage_message(self) -> str:
        return "[Shift-Left QA] UI/API contract stage completed: data-testid locator contract generated."

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)

        return {
            **result,
            "current_node": GraphNodes.CONTRACT,
            "execution_status": WorkflowStatus.RUNNING,
        }
