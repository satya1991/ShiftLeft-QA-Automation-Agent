from app.agents.failure_analysis.agent import FailureAnalysisAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState


class FailureAnalysisNode(BaseNode):

    def __init__(self) -> None:
        self._agent = FailureAnalysisAgent()

    @property
    def node_name(self) -> str:
        return GraphNodes.FAILURE_ANALYSIS

    @property
    def jira_stage_message(self) -> str:
        return (
            "[Shift-Left QA] Failure Investigation completed. "
            "Routing back to Developer Guideline Agent for revised guidance."
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        result = self._agent.run(state)
        retry = state.get("retry_count", 0)

        return {
            **result,
            "current_node": GraphNodes.FAILURE_ANALYSIS,
            "execution_status": WorkflowStatus.FAILED,
            "retry_count": retry + 1,
        }
