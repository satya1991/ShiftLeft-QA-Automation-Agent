from abc import ABC, abstractmethod
from time import perf_counter
import logging
from typing import Any

from app.graph.state import WorkflowState


logger = logging.getLogger(__name__)


class BaseAgent(ABC):
    """
    Base class for all AI Agents.

    Responsibilities
    ----------------
    - AI execution lifecycle
    - Logging
    - Execution timing
    - Common helper methods

    Subclasses implement only the business reasoning.
    """

    @property
    @abstractmethod
    def agent_name(self) -> str:
        """Unique agent name."""
        pass

    @abstractmethod
    def execute(self, state: WorkflowState) -> Any:
        """
        Execute the AI reasoning.

        Must be implemented by every agent.
        """
        pass

    def run(self, state: WorkflowState) -> Any:
        """
        Standard execution wrapper used by all agents.
        """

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