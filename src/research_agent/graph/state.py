from typing import Annotated, List, Literal, Optional
from typing_extensions import TypedDict

from pydantic import BaseModel, Field
from langgraph.graph.message import add_messages
from langchain_core.messages import BaseMessage


class Source(BaseModel):
    title: str = Field(..., description="The title of the source")
    url: str
    content: str
    score: Optional[float] = None


class ResearchState(TypedDict):
    messages: Annotated[List[BaseMessage], add_messages]

    question: str

    search_queries: List[str]

    sources: List[Source]

    research_notes: List[str]

    key_insights: List[str]

    final_answer: Optional[str]

    citations: List[str]

    iteration: int

    max_iterations: int

    is_complete: bool

    next_action: Optional[
        Literal[
            "planner",
            "search",
            "analyze",
            "synthesize",
            "end",
        ]
    ]