"""
Builds and compiles the LangGraph workflow for the ticket processing pipeline.

This module defines the execution graph, connecting the search, extraction,
and reporting nodes in a linear sequence. It also sets up the entry point
for the workflow.
"""

from langgraph.graph import StateGraph, START, END

from .state import State
from . import nodes  # Import the node functions

def build_ticket_pipeline() -> StateGraph:
    """
    Creates and returns a compiled LangGraph workflow.

    The workflow follows a linear sequence:
    1. search_node: Performs a web search.
    2. extract_node: Extracts structured data using an LLM.
    3. report_node: Generates a final report.

    Returns:
        A compiled StateGraph application ready for invocation.
    """
    # Initialize the graph with the shared State definition
    graph: StateGraph = StateGraph(State)

    # Add the three processing nodes
    graph.add_node("search", nodes.search_node)
    graph.add_node("extract", nodes.extract_node)
    graph.add_node("report", nodes.report_node)

    # Define the execution flow: START -> search -> extract -> report -> END
    graph.add_edge(START, "search")
    graph.add_edge("search", "extract")
    graph.add_edge("extract", "report")
    graph.add_edge("report", END)

    # Compile the graph into a runnable application
    app: StateGraph = graph.compile()
    return app