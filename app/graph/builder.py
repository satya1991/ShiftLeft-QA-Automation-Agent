from langgraph.graph import END, START, StateGraph
from langgraph.checkpoint.memory import MemorySaver

from app.graph.constants import GraphNodes
from app.graph.nodes.context_node import ContextNode
from app.graph.nodes.contract_node import ContractNode
from app.graph.nodes.qa_test_architect_node import QATestArchitectNode
from app.graph.nodes.developer_guideline_node import DeveloperGuidelineNode
from app.graph.nodes.automation_coding_node import AutomationCodingNode
from app.graph.nodes.validation_node import ValidationNode
from app.graph.nodes.failure_analysis_node import FailureAnalysisNode
from app.graph.state import WorkflowState


def _after_failure(state: WorkflowState) -> str:
    if state.get("retry_count", 0) < 2:
        return GraphNodes.DEVELOPER_GUIDELINE
    return END


def _validation_router(state: WorkflowState) -> str:
    if state.get("validation_passed", False):
        return END
    return GraphNodes.FAILURE_ANALYSIS


class GraphBuilder:

    def __init__(self) -> None:
        self.builder = StateGraph(WorkflowState)
        self.checkpointer = MemorySaver()

    def build(self):
        g = self.builder

        g.add_node(GraphNodes.CONTEXT, ContextNode())
        g.add_node(GraphNodes.CONTRACT, ContractNode())
        g.add_node(GraphNodes.QA_TEST_ARCHITECT, QATestArchitectNode())
        g.add_node(GraphNodes.DEVELOPER_GUIDELINE, DeveloperGuidelineNode())
        g.add_node(GraphNodes.AUTOMATION_CODING, AutomationCodingNode())
        g.add_node(GraphNodes.VALIDATION, ValidationNode())
        g.add_node(GraphNodes.FAILURE_ANALYSIS, FailureAnalysisNode())

        g.add_edge(START, GraphNodes.CONTEXT)
        g.add_edge(GraphNodes.CONTEXT, GraphNodes.CONTRACT)
        g.add_edge(GraphNodes.CONTRACT, GraphNodes.QA_TEST_ARCHITECT)
        g.add_edge(GraphNodes.QA_TEST_ARCHITECT, GraphNodes.DEVELOPER_GUIDELINE)
        g.add_edge(GraphNodes.DEVELOPER_GUIDELINE, GraphNodes.AUTOMATION_CODING)
        g.add_edge(GraphNodes.AUTOMATION_CODING, GraphNodes.VALIDATION)

        g.add_conditional_edges(
            GraphNodes.VALIDATION,
            _validation_router,
            {END: END, GraphNodes.FAILURE_ANALYSIS: GraphNodes.FAILURE_ANALYSIS},
        )

        g.add_conditional_edges(
            GraphNodes.FAILURE_ANALYSIS,
            _after_failure,
            {
                GraphNodes.DEVELOPER_GUIDELINE: GraphNodes.DEVELOPER_GUIDELINE,
                END: END,
            },
        )

        return g.compile(
            checkpointer=self.checkpointer,
            interrupt_after=[
                GraphNodes.QA_TEST_ARCHITECT,
                GraphNodes.DEVELOPER_GUIDELINE,
                GraphNodes.AUTOMATION_CODING,
                GraphNodes.FAILURE_ANALYSIS,
            ],
        )
