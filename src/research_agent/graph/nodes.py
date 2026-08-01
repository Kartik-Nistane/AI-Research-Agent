import json

from langchain_core.messages import AIMessage, HumanMessage

from ..config import llm
from ..prompts.prompt import build_research_planner_prompt
from ..tools.tools import search_tavily
from .state import ResearchState, Source


def planner_node(state: ResearchState) -> ResearchState:
    question = state.get("question", "").strip()

    if not question:
        state["next_action"] = "end"
        state["is_complete"] = True
        return state

    prompt = build_research_planner_prompt(question)
    response = llm.invoke(prompt)
    content = response.content if hasattr(response, "content") else str(response)

    try:
        payload = json.loads(content)
    except json.JSONDecodeError:
        payload = {
            "research_goal": question,
            "outline": [question],
            "search_queries": [question],
        }

    research_goal = payload.get("research_goal") or question
    outline = payload.get("outline") or [question]
    search_queries = payload.get("search_queries") or [question]

    state["research_notes"] = [
        f"Research goal: {research_goal}",
        *[f"Step {index + 1}: {item}" for index, item in enumerate(outline)],
    ]
    state["search_queries"] = search_queries
    state["next_action"] = "search"
    state["iteration"] = state.get("iteration", 0) + 1
    state["is_complete"] = False
    state["messages"] = [
        *state.get("messages", []),
        HumanMessage(content=prompt),
        AIMessage(content=content),
    ]
    return state


def search_node(state: ResearchState) -> ResearchState:
    queries = state.get("search_queries", [])

    if not queries:
        state["next_action"] = "analyze"
        state["is_complete"] = False
        return state

    collected_sources = []
    seen_urls = set()

    for query in queries:
        try:
            results = search_tavily.invoke({"query": query, "max_results": 5}) or []
        except Exception:
            results = []

        for item in results:
            url = (item or {}).get("url")
            if not url or url in seen_urls:
                continue

            seen_urls.add(url)
            collected_sources.append(
                Source(
                    title=(item or {}).get("title") or "Untitled source",
                    url=url,
                    content=(item or {}).get("content") or "",
                    score=(item or {}).get("score"),
                )
            )

    state["sources"] = collected_sources
    state["research_notes"] = list(state.get("research_notes", [])) + [
        f"Searched {len(queries)} query(s) and collected {len(collected_sources)} source(s)."
    ]
    state["next_action"] = "analyze"
    state["iteration"] = state.get("iteration", 0) + 1
    state["is_complete"] = False
    return state


def analyze_node(state: ResearchState) -> ResearchState:
    sources = state.get("sources", [])

    if not sources:
        state["key_insights"] = []
        state["citations"] = []
        state["research_notes"] = list(state.get("research_notes", [])) + [
            "No sources were available for analysis."
        ]
        state["next_action"] = "synthesize"
        state["iteration"] = state.get("iteration", 0) + 1
        state["is_complete"] = False
        return state

    analysis_prompt = [
        "You are an expert research analyst.",
        "Review the sources below and extract the most important findings relevant to the user's research question.",
        "Return valid JSON only with the following schema:",
        '{"key_insights": ["insight 1", "insight 2", "insight 3"], "citations": ["https://example.com/source-1", "https://example.com/source-2"]}',
        "",
    ]

    for index, source in enumerate(sources, start=1):
        content = (source.content or "").strip().replace("\n", " ")
        if len(content) > 1800:
            content = content[:1800].rstrip() + "..."
        analysis_prompt.append(
            f"[Source {index}]\nTitle: {source.title}\nURL: {source.url}\nContent: {content}\n"
        )

    prompt = "\n".join(analysis_prompt)

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
    except Exception:
        content = ""

    payload = {}
    try:
        payload = json.loads(content)
    except (TypeError, ValueError):
        payload = {}

    key_insights = payload.get("key_insights") if isinstance(payload, dict) else []
    citations = payload.get("citations") if isinstance(payload, dict) else []

    if not isinstance(key_insights, list) or not key_insights:
        key_insights = []
        for source in sources[:3]:
            snippet = " ".join((source.content or "").split())
            if len(snippet) > 220:
                snippet = snippet[:220].rstrip() + "..."
            key_insights.append(f"{source.title}: {snippet}")

    if not isinstance(citations, list) or not citations:
        citations = [source.url for source in sources if getattr(source, "url", None)]

    unique_citations = []
    seen_urls = set()
    for citation in citations + [source.url for source in sources if getattr(source, "url", None)]:
        if citation and citation not in seen_urls:
            seen_urls.add(citation)
            unique_citations.append(citation)

    state["key_insights"] = key_insights
    state["citations"] = unique_citations
    state["research_notes"] = list(state.get("research_notes", [])) + [
        f"Analyzed {len(sources)} source(s) and extracted {len(key_insights)} insight(s)."
    ]
    state["next_action"] = "synthesize"
    state["iteration"] = state.get("iteration", 0) + 1
    state["is_complete"] = False
    state["messages"] = [
        *state.get("messages", []),
        HumanMessage(content=prompt),
        AIMessage(content=content or "{}"),
    ]
    return state


def synthesize_node(state: ResearchState) -> ResearchState:
    question = state.get("question", "").strip()
    notes = state.get("research_notes", []) or []
    insights = state.get("key_insights", []) or []
    citations = state.get("citations", []) or []

    if not question:
        state["final_answer"] = "No research question was provided."
        state["next_action"] = "end"
        state["is_complete"] = True
        return state

    synthesis_prompt = [
        "You are an expert research synthesizer.",
        f"User question: {question}",
        "",
        "Use the findings below to answer the user's research question clearly and accurately.",
        "Return valid JSON only with this schema:",
        '{"answer": "final answer in plain language", "key_findings": ["finding 1", "finding 2"], "sources": ["https://example.com/source-1"]}',
        "",
        "Research findings:",
    ]

    if insights:
        synthesis_prompt.extend(f"- {insight}" for insight in insights)
    else:
        synthesis_prompt.append("- No direct insights were extracted from the available sources.")

    synthesis_prompt.extend(["", "Citations:"])
    if citations:
        synthesis_prompt.extend(f"- {citation}" for citation in citations)
    else:
        synthesis_prompt.append("- No citations were collected.")

    prompt = "\n".join(synthesis_prompt)

    try:
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, "content") else str(response)
    except Exception:
        content = ""

    payload = {}
    try:
        payload = json.loads(content)
    except (TypeError, ValueError):
        payload = {}

    answer = payload.get("answer") if isinstance(payload, dict) else None
    key_findings = payload.get("key_findings") if isinstance(payload, dict) else None
    sources = payload.get("sources") if isinstance(payload, dict) else None

    if not isinstance(answer, str) or not answer.strip():
        if insights:
            answer = "Based on the available research, " + " ".join(insights[:3])
        else:
            answer = "I could not find enough reliable sources to answer this question with confidence."

    if not isinstance(key_findings, list) or not key_findings:
        key_findings = insights[:5]

    if not isinstance(sources, list) or not sources:
        sources = citations or []

    unique_sources = []
    seen = set()
    for source in sources:
        if source and source not in seen:
            seen.add(source)
            unique_sources.append(source)

    state["final_answer"] = answer.strip()
    state["key_insights"] = list(key_findings)
    state["citations"] = unique_sources
    state["research_notes"] = list(notes) + ["Synthesized final answer from available findings."]
    state["next_action"] = "end"
    state["iteration"] = state.get("iteration", 0) + 1
    state["is_complete"] = True
    state["messages"] = [
        *state.get("messages", []),
        HumanMessage(content=prompt),
        AIMessage(content=content or json.dumps({"answer": answer, "key_findings": key_findings, "sources": unique_sources})),
    ]
    return state


def end_node(state: ResearchState) -> ResearchState:
    # TODO: Final cleanup if needed
    return state