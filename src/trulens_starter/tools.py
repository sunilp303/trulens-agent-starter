"""Example tools the agent can call. Replace with your real tools."""

from __future__ import annotations

import math
import os
from typing import Annotated

from langchain_core.tools import tool


@tool
def calculator(expression: Annotated[str, "A Python math expression, e.g. '2*pi*7'"]) -> str:
    """Evaluate a basic arithmetic expression and return the result as a string."""
    try:
        allowed = {k: getattr(math, k) for k in ("pi", "e", "sqrt", "log", "sin", "cos", "tan")}
        result = eval(expression, {"__builtins__": {}}, allowed)  # noqa: S307 — sandboxed
        return str(result)
    except Exception as exc:
        return f"calculator error: {exc!r}"


@tool
def web_search(
    query: Annotated[str, "Search query"],
) -> str:
    """Search the public web via Tavily. Returns a concatenated text snippet of top results."""
    if not os.environ.get("TAVILY_API_KEY"):
        return "web_search unavailable: TAVILY_API_KEY not set."
    try:
        from langchain_tavily import TavilySearch
    except ImportError:
        return "web_search unavailable: install with `pip install -e '.[tools]'`."

    results = TavilySearch(max_results=5).invoke(query).get("results", [])
    if not results:
        return "No results."
    return "\n\n".join(f"- {r.get('title', '')}\n  {r.get('content', '')}" for r in results)


TOOLS = [calculator, web_search]
