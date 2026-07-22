from abc import ABC, abstractmethod
from time import perf_counter
import logging

from app.graph.state import WorkflowState


logger = logging.getLogger(__name__)


class BaseNode(ABC):
    """
    Base class for all LangGraph nodes.

    Responsibilities:
    - Logging
    - Execution timing
    - Basic state validation
    - Exception handling

    AI reasoning belongs inside the corresponding Agent.
    """

    @property
    @abstractmethod
    def node_name(self) -> str:
        """Unique name of the node."""
        pass

    @abstractmethod
    def execute(self, state: WorkflowState) -> WorkflowState:
        """
        Business logic implemented by derived nodes.
        """
        pass

    def __call__(self, state: WorkflowState) -> WorkflowState:
        """
        Makes every node directly callable by LangGraph.
        """

        logger.info("[%s] Started", self.node_name)

        start = perf_counter()

        try:
            result = self.execute(state)

            elapsed = perf_counter() - start

            logger.info(
                "[%s] Completed in %.2f sec",
                self.node_name,
                elapsed,
            )

            return result

        except Exception:
            logger.exception("[%s] Failed", self.node_name)
            raise