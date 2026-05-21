from typing import Annotated
from langgraph.graph.message import add_messages
from typing_extensions import TypedDict


class ResearchState(TypedDict):
    # The user's original question
    query: str

    # Full conversation: user messages + agent tool calls + tool results
    messages: Annotated[list, add_messages]

    # Final markdown report written by the agent
    report: str
