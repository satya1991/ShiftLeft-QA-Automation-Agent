from langgraph.graph import END,START,StateGraph

from app.graph.constants import GraphNodes
from app.graph.state import WorkflowState


class GraphBuilder:
    def __init__(self):
        self.builder=StateGraph(WorkflowState)

    def build(self):
        self.builder.add_edge(START,END)
        return self.builder.compile()    