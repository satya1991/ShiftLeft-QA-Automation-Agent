from app.agents.failure_analysis.agent import FailureAnalysisAgent
from app.core.config import settings
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class FailureAnalysisNode(BaseNode):

    def __init__(self) -> None:
        self._agent = FailureAnalysisAgent()
        self._jira_note = (
            "[Shift-Left QA] Failure Investigation completed. "
            "Routing back to Developer Guideline Agent for revised guidance."
        )

    @property
    def node_name(self) -> str:
        return GraphNodes.FAILURE_ANALYSIS

    @property
    def jira_stage_message(self) -> str:
        return self._jira_note

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)
        retry = int(state.get("retry_count", 0) or 0) + 1
        max_retries = max(1, int(getattr(settings, "MAX_VALIDATION_RETRIES", 10) or 10))
        exhausted = retry >= max_retries

        if exhausted:
            self._jira_note = (
                f"[Shift-Left QA] Failure Investigation completed (retry {retry}/{max_retries}). "
                "Maximum validation retries reached — workflow marked FAILED."
            )
            status = WorkflowStatus.FAILED
        else:
            self._jira_note = (
                f"[Shift-Left QA] Failure Investigation completed (retry {retry}/{max_retries}). "
                "Routing back to Developer Guideline Agent for revised bug-fix guidance."
            )
            status = WorkflowStatus.RUNNING

        return {
            **result,
            "current_node": GraphNodes.FAILURE_ANALYSIS,
            "execution_status": status,
            "retry_count": retry,
        }
