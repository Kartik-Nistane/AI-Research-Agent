import argparse
from typing import Any

from .graph.builder import build_research_graph


def run_research(question: str, max_iterations: int = 5) -> dict[str, Any]:
    """Run the research workflow for a single question."""
    graph = build_research_graph()

    initial_state = {
        "messages": [],
        "question": question.strip(),
        "search_queries": [],
        "sources": [],
        "research_notes": [],
        "key_insights": [],
        "final_answer": None,
        "citations": [],
        "iteration": 0,
        "max_iterations": max_iterations,
        "is_complete": False,
        "next_action": "planner",
    }

    return graph.invoke(initial_state)


def main() -> int:
    parser = argparse.ArgumentParser(description="Research agent CLI")
    parser.add_argument("question", nargs="?", default="", help="Question to research")
    parser.add_argument("-q", "--query", dest="query", help="Question to research")
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=5,
        help="Maximum number of research iterations to allow",
    )
    args = parser.parse_args()

    question = (args.query or args.question or "").strip()
    if not question:
        question = input("Enter your research question: ").strip()

    if not question:
        print("A research question is required.")
        return 1

    result = run_research(question, max_iterations=args.max_iterations)
    answer = result.get("final_answer") or "No final answer was generated."

    print("\nResearch Answer\n")
    print(answer)

    citations = result.get("citations") or []
    if citations:
        print("\nSources:")
        for citation in citations:
            print(f"- {citation}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
