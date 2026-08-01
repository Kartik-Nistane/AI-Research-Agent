import json
import sys
from pathlib import Path
from typing import Any, Iterator

import streamlit as st

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from research_agent.graph.builder import build_research_graph


def build_research_state(question: str, max_iterations: int = 5) -> dict[str, Any]:
    return {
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


def stream_research(question: str, max_iterations: int = 5) -> Iterator[dict[str, Any]]:
    graph = build_research_graph()
    initial_state = build_research_state(question, max_iterations=max_iterations)

    try:
        for event in graph.stream(initial_state, stream_mode="updates"):
            if not isinstance(event, dict):
                yield {"node": "graph", "state": {"value": event}}
                continue

            for node_name, node_state in event.items():
                if isinstance(node_state, dict):
                    yield {"node": node_name, "state": node_state}
                else:
                    yield {"node": node_name, "state": {"value": node_state}}
    except Exception as exc:  # pragma: no cover - UI safety path
        yield {"node": "error", "state": {"error": str(exc)}}


def stream_research_ui(question: str) -> tuple[list[str], str | None]:
    chunks: list[str] = []
    final_answer: str | None = None

    for event in stream_research(question):
        node = event.get("node", "unknown")
        payload = event.get("state", {})

        if node == "error":
            chunks.append(f"Node: {node}\n{json.dumps(payload, ensure_ascii=False, indent=2)}\n\n")
            continue

        filtered_payload = {
            key: value for key, value in payload.items() if key in {"research_notes", "search_queries", "sources", "key_insights", "final_answer", "citations", "is_complete", "next_action"}
        }

        if node == "synthesize":
            final_answer = payload.get("final_answer") or payload.get("answer") or payload.get("key_insights")

        chunks.append(f"Node: {node}\n{json.dumps(filtered_payload, ensure_ascii=False, indent=2, default=str)}\n\n")

    return chunks, final_answer


def build_full_project_report(final_answer: str | None) -> str:
    answer = final_answer.strip() if final_answer and final_answer.strip() else "The workflow did not generate a final answer."

    section_titles = [
        "1. **Project Title**",
        "2. **Introduction**",
        "3. **Problem Statement**",
        "4. **Objectives**",
        "5. **Proposed Solution**",
        "6. **System Architecture**",
        "7. **Research Workflow**",
        "8. **Workflow Diagram**",
        "9. **Modules / AI Agents**",
        "- Planner Agent",
        "- Search Agent",
        "- Analysis Agent",
        "- Report Generator Agent",
        "- Review Agent",
        "10. **Workflow Execution**",
        "11. **Technologies Used**",
        "12. **System Requirements**",
        "13. **Implementation**",
        "14. **Frontend Design**",
        "15. **Backend Design**",
        "16. **API Integration**",
        "17. **Data Flow**",
        "18. **Output Generation**",
        "19. **Features**",
        "20. **Advantages**",
        "21. **Challenges Faced**",
        "22. **Results**",
        "23. **Future Enhancements**",
        "24. **Conclusion**",
    ]

    sections = "\n\n".join(section_titles)
    workflow_section = f"\n\n### Workflow Section\n\n{answer}"
    return f"{sections}{workflow_section}"


def render_research_form() -> None:
    st.header("Research workflow")

    with st.form("research_form", clear_on_submit=False):
        question = st.text_area(
            "Research question",
            height=160,
            placeholder="Example: What are the latest trends in AI research for 2026?",
        )
        submitted = st.form_submit_button("Run research")

    if submitted and question.strip():
        status = st.status("Research is running...", expanded=True)
        try:
            with status:
                st.subheader("Live node output")
                chunks, final_answer = stream_research_ui(question)
                if not chunks:
                    raise RuntimeError("No streaming output was produced.")
                st.write_stream(iter(chunks))

            status.update(label="Research completed successfully", state="complete", expanded=False)

            st.subheader("Full final output")
            report = build_full_project_report(final_answer)
            st.markdown(report)
            st.caption("Full output is shown without truncation.")
            st.success("The research run finished successfully.")
        except Exception as exc:
            status.update(label="Research failed", state="error", expanded=False)
            st.error(f"The research workflow failed: {exc}")
    elif submitted:
        st.warning("Please enter a research question.")


def render_custom_css() -> None:
    st.markdown(
        """
        <style>
            .stApp { background: linear-gradient(180deg, #020817 0%, #0f172a 100%); }
            .stTextArea > div > div > textarea {
                background: rgba(15,23,42,0.8); color: white; border-radius: 10px;
            }
            .stButton > button {
                background: linear-gradient(90deg, #5b8def 0%, #8b5cf6 100%);
                color: white; border: none; border-radius: 10px; font-weight: 700;
            }
            code {
                white-space: pre-wrap;
            }
        </style>
        """,
        unsafe_allow_html=True,
    )


def main() -> None:
    st.set_page_config(page_title="ResearchFlow", page_icon="🔎", layout="wide")
    render_custom_css()
    st.title("ResearchFlow")
    st.caption("LangGraph research agent running directly in Streamlit with streaming updates from each node.")
    render_research_form()


if __name__ == "__main__":
    main()
