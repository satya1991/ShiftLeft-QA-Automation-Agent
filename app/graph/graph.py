"""Compiled LangGraph application singleton."""

from app.graph.builder import GraphBuilder

_builder = GraphBuilder()
graph = _builder.build()
