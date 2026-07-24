from abc import ABC, abstractmethod
from time import perf_counter
import logging
from typing import Any

from app.graph.state import WorkflowState

logger = logging.getLogger(__name__)


class BaseAgent(ABC):

    @property
    @abstractmethod
    def agent_name(self) -> str:
        pass

    @abstractmethod
    def execute(self, state: WorkflowState) -> Any:
        pass

    def run(self, state: WorkflowState) -> Any:
        logger.info("[%s] Started", self.agent_name)

        start = perf_counter()

        try:
            result = self.execute(state)

            elapsed = perf_counter() - start

            logger.info(
                "[%s] Completed in %.2f sec",
                self.agent_name,
                elapsed,
            )

            return result

        except Exception:
            logger.exception("[%s] Failed", self.agent_name)
            raise
