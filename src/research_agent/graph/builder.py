from langgraph.graph import StateGraph, START, END

from .state import ResearchState
from .nodes import (
    planner_node,
    search_node,
    analyze_node,
    synthesize_node,
    end_node,
)


def build_research_graph():
    """Builds and compiles the research graph."""

    builder = StateGraph(ResearchState)

    # Add nodes
    builder.add_node("planner", planner_node)
    builder.add_node("search", search_node)
    builder.add_node("analyze", analyze_node)
    builder.add_node("synthesize", synthesize_node)
    builder.add_node("end", end_node)

    # Add edges
    builder.add_edge(START, "planner")
    builder.add_edge("planner", "search")
    builder.add_edge("search", "analyze")
    builder.add_edge("analyze", "synthesize")
    builder.add_edge("synthesize", "end")
    builder.add_edge("end", END)

    return builder.compile()