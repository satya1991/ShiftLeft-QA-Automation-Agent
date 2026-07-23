from app.agents.developer_guideline.agent import DeveloperGuidelineAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class DeveloperGuidelineNode(BaseNode):

    def __init__(self) -> None:
        self._agent = DeveloperGuidelineAgent()
        self._jira_note = (
            "[Shift-Left QA] Developer Guideline Agent (Technical Lead) completed: "
            "data-testid IDs and implementation guidance ready for the development team."
        )

    @property
    def node_name(self) -> str:
        return GraphNodes.DEVELOPER_GUIDELINE

    @property
    def jira_stage_message(self) -> str:
        return self._jira_note

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)

        if state.get("failure_analysis"):
            status = WorkflowStatus.AWAITING_BUG_FIX
            self._jira_note = (
                "[Shift-Left QA] Developer Guideline Agent updated after test failure. "
                "Awaiting Bug Fix by the development team before revalidation."
            )
        else:
            status = WorkflowStatus.AWAITING_FEATURE_DEV
            self._jira_note = (
                "[Shift-Left QA] Developer Guideline Agent (Technical Lead) completed. "
                "Awaiting Feature Development by the development team."
            )

        return {
            **result,
            "current_node": GraphNodes.DEVELOPER_GUIDELINE,
            "execution_status": status,
        }
