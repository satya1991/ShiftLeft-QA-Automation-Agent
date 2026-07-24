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
            # Keep the last tested upload for bug-fix ZIP downloads, but require a
            # fresh upload / QA env before Continue is enabled again.
            last_path = (
                state.get("feature_package_path")
                or state.get("last_tested_package_path")
            )
            last_name = (
                state.get("feature_package_name")
                or state.get("last_tested_package_name")
            )
            return {
                **result,
                "current_node": GraphNodes.DEVELOPER_GUIDELINE,
                "execution_status": status,
                "feature_package_uploaded": False,
                "feature_package_path": None,
                "feature_package_name": None,
                "last_tested_package_path": last_path,
                "last_tested_package_name": last_name,
                "bug_fixed": False,
            }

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
