import os
from typing import Any

from langchain_core.tools import tool

try:
    from tavily import TavilyClient
except ImportError:  # pragma: no cover
    TavilyClient = None


@tool
def search_tavily(query: str, max_results: int = 5) -> list[dict[str, Any]]:
    """Search the web with Tavily and return up to 5 results."""
    if not query or not query.strip():
        return []

    if TavilyClient is None:
        raise ImportError(
            "The 'tavily' package is not installed. Install it with: pip install tavily-python"
        )

    api_key = os.getenv("TAVILY_API_KEY")
    if not api_key:
        raise ValueError("TAVILY_API_KEY is not set in the environment.")

    limit = max(1, min(int(max_results), 5))
    client = TavilyClient(api_key)
    response = client.search(query=query.strip(), max_results=limit)

    results = response.get("results", []) if isinstance(response, dict) else []
    return [
        {
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", ""),
            "score": item.get("score"),
        }
        for item in results[:limit]
    ]


# Optional direct access for LangChain/LangGraph usage
# Example: tools = [search_tavily]

tavily_search_tool = search_tavily
