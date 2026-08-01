RESEARCH_PLANNER_TEMPLATE = """
You are an expert research planner.

Goal:
Create a concise research plan for the user question below.
Return valid JSON only with no markdown fences or extra text.

Required JSON schema:
{{
  "research_goal": "short objective summarizing what must be answered",
  "outline": [
    "first major angle to investigate",
    "second major angle to investigate",
    "third major angle to investigate"
  ],
  "search_queries": [
    "specific query for search engine 1",
    "specific query for search engine 2",
    "specific query for search engine 3"
  ]
}}

User question:
{question}
"""


def build_research_planner_prompt(question: str) -> str:
    return RESEARCH_PLANNER_TEMPLATE.format(question=question.strip())
