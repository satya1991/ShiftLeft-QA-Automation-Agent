import json
import logging

from app.agents.context.agent import ContextAgent
from app.graph.constants import GraphNodes, WorkflowStatus
from app.graph.nodes.base_node import BaseNode
from app.graph.state import WorkflowState
from app.tools.jira_tool import JiraTool
from app.tools.prd_tool import PRDTool
from app.tools.figma_tool import FigmaTool

logger = logging.getLogger(__name__)


class ContextNode(BaseNode):

    def __init__(self) -> None:
        self._agent = ContextAgent()
        self._jira = JiraTool()
        self._prd = PRDTool()
        self._figma = FigmaTool()

    @property
    def node_name(self) -> str:
        return GraphNodes.CONTEXT

    @property
    def jira_stage_message(self) -> str:
        return (
            "[Shift-Left QA] Context Agent (Business Analyst) completed: "
            "business context analysis and data-testid locator contract generated."
        )

    def execute(self, state: WorkflowState) -> WorkflowState:
        context_parts: list[str] = []

        jira_key = state.get("jira_key")
        if jira_key:
            try:
                story = self._jira.get_story(jira_key)
                context_parts.append(
                    f"=== JIRA STORY ({jira_key}) ===\n{story.model_dump_json(indent=2)}"
                )
            except Exception as exc:
                # Real Jira only — do not silently substitute mock tickets.
                raise RuntimeError(
                    f"Live Jira issue '{jira_key}' could not be loaded. "
                    f"Use a real key from your SCRUM project (e.g. SCRUM-1 … SCRUM-5). "
                    f"Details: {exc}"
                ) from exc

        try:
            prd = self._prd.get_prd(jira_key or "")
            if prd:
                context_parts.append(f"=== PRD ===\n{prd}")
        except Exception:
            logger.warning("PRD fetch failed")

        try:
            figma = self._figma.get_layout()
            if figma and "error" not in figma:
                context_parts.append(f"=== FIGMA LAYOUT ===\n{json.dumps(figma, indent=2)}")
        except Exception:
            logger.warning("Figma fetch failed")

        enriched_context = "\n\n".join(context_parts)
        enriched_state = {**state, "retrieved_context": enriched_context}
        result = self._agent.run(enriched_state)

        return {
            **result,
            "retrieved_context": enriched_context,
            "current_node": GraphNodes.CONTEXT,
            "execution_status": WorkflowStatus.RUNNING,
        }
