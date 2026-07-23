from app.agents.automation_coding.agent import AutomationCodingAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class AutomationCodingNode(BaseNode):

    def __init__(self) -> None:
        self._agent = AutomationCodingAgent()

    @property
    def node_name(self) -> str:
        return GraphNodes.AUTOMATION_CODING

    @property
    def jira_stage_message(self) -> str:
        return (
            "[Shift-Left QA] Automation Coding Agent completed: Playwright tests, "
            "page objects, and fixtures generated. Awaiting Automation Lead / SDET review."
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)

        return {
            **result,
            "current_node": GraphNodes.AUTOMATION_CODING,
            "execution_status": WorkflowStatus.AWAITING_AUTOMATION_REVIEW,
            "automation_approved": False,
        }
