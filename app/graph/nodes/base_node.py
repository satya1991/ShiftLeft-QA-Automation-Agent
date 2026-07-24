from abc import ABC, abstractmethod
from time import perf_counter
import logging

from app.graph.state import WorkflowState
from app.integrations.jira.service import JiraService

logger = logging.getLogger(__name__)

_jira = JiraService()


class BaseNode(ABC):

    @property
    @abstractmethod
    def node_name(self) -> str:
        pass

    @abstractmethod
    def execute(self, state: WorkflowState) -> WorkflowState:
        pass

    @property
    def jira_stage_message(self) -> str:
        return f"[Shift-Left QA] Stage completed: {self.node_name}"

    def _update_jira(self, state: WorkflowState) -> None:
        jira_key = state.get("jira_key")
        if not jira_key:
            return
        try:
            # Prefer message from execute() result when nodes set execution_status
            status = state.get("execution_status") or ""
            message = self.jira_stage_message
            if status and status not in message:
                message = f"{message} (workflow status: {status})"
            _jira.add_comment(jira_key, message)
        except Exception:
            logger.warning("Jira update failed for %s at %s", jira_key, self.node_name)

    def __call__(self, state: WorkflowState) -> WorkflowState:
        logger.info("[%s] Started", self.node_name)
        start = perf_counter()

        try:
            result = self.execute(state)
            elapsed = perf_counter() - start
            logger.info("[%s] Completed in %.2f sec", self.node_name, elapsed)
            # Merge result into state view for richer Jira notes
            merged = {**state, **result} if isinstance(result, dict) else state
            self._update_jira(merged)
            return result
        except Exception:
            logger.exception("[%s] Failed", self.node_name)
            raise
