"""Minimal planner/executor/tool-node LangGraph agent, instrumented for TruLens.

Pattern adapted from:
  examples/quickstart/web-search-agent-evaluation.ipynb (sections 1-8)
in the TruLens repo. Stripped to the essentials — replace the tools/nodes with
your real agent while keeping the @instrument decorators in place.
"""

from __future__ import annotations

import json
from typing import Any, Literal, Optional

from langchain_core.messages import HumanMessage
from langgraph.graph import END, START, MessagesState, StateGraph
from langgraph.prebuilt import create_react_agent
from langgraph.types import Command
from trulens.core.otel.instrument import instrument
from trulens.otel.semconv.trace import SpanAttributes

from .tools import TOOLS

MAX_REPLANS = 2


class State(MessagesState):
    user_query: Optional[str]
    plan: Optional[dict[str, Any]]
    current_step: int
    agent_query: Optional[str]
    replan_flag: Optional[bool]
    replan_attempts: Optional[dict[int, int]]
    final_answer: Optional[str]


PLAN_PROMPT = """You are the Planner in a tool-using agent.
Break the user's query into 1-4 numbered steps. Each step calls the `tool_user`
agent which has these tools: {tool_names}.

Return ONLY valid JSON in this shape:
{{
  "1": {{"action": "<what to do>", "query": "<exact tool query>"}},
  "2": {{...}}
}}

User query: {query}
"""

EXECUTOR_PROMPT = """You are the Executor. The current plan is:
{plan}

The user's original query was: {query}
Current step: {step}
Previous tool outputs (most recent last):
{history}

Decide the next move. Return ONLY JSON:
{{
  "goto": "tool_user" | "synthesizer",
  "query": "<query for the tool_user, or empty for synthesizer>",
  "reason": "<1 sentence>"
}}

Pick "synthesizer" when you have enough information to answer the user.
Pick "tool_user" otherwise and provide the next tool query.
"""


def _to_json(text: Any) -> dict:
    raw = text if isinstance(text, str) else str(text)
    # Strip Markdown fences if the model added them.
    raw = raw.strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    return json.loads(raw)


def build_graph(chat_llm) -> Any:
    """Compile the planner → executor → tool_user / synthesizer graph."""

    tool_agent = create_react_agent(
        chat_llm,
        tools=TOOLS,
        prompt=(
            "You are a tool-using assistant. Use the provided tools to answer the query. "
            "When you have enough information, return the answer in plain text."
        ),
    )

    def planner_node(state: State) -> Command[Literal["executor"]]:
        query = state.get("user_query") or state["messages"][0].content
        tool_names = ", ".join(t.name for t in TOOLS)
        reply = chat_llm.invoke(
            [HumanMessage(content=PLAN_PROMPT.format(tool_names=tool_names, query=query))]
        )
        try:
            plan = _to_json(reply.content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Planner returned invalid JSON: {reply.content!r}") from exc

        return Command(
            update={
                "plan": plan,
                "user_query": query,
                "current_step": 1,
                "replan_flag": False,
                "replan_attempts": {},
                "messages": [HumanMessage(content=reply.content, name="planner")],
            },
            goto="executor",
        )

    def executor_node(state: State) -> Command[Literal["tool_user", "synthesizer"]]:
        plan = state.get("plan") or {}
        step = state.get("current_step", 1)
        history = [
            m.content
            for m in (state.get("messages") or [])
            if getattr(m, "name", None) == "tool_user"
        ][-4:]

        reply = chat_llm.invoke(
            [
                HumanMessage(
                    content=EXECUTOR_PROMPT.format(
                        plan=json.dumps(plan, indent=2),
                        query=state.get("user_query", ""),
                        step=step,
                        history="\n---\n".join(history) or "(none yet)",
                    )
                )
            ]
        )
        try:
            decision = _to_json(reply.content)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Executor returned invalid JSON: {reply.content!r}") from exc

        goto = decision.get("goto", "synthesizer")
        return Command(
            update={
                "agent_query": decision.get("query", ""),
                "current_step": step + 1,
                "messages": [HumanMessage(content=reply.content, name="executor")],
            },
            goto=goto if goto in ("tool_user", "synthesizer") else "synthesizer",
        )

    @instrument(
        span_type=SpanAttributes.SpanType.RETRIEVAL,
        attributes=lambda ret, exception, *args, **kwargs: {
            SpanAttributes.RETRIEVAL.QUERY_TEXT: (args[0] or {}).get("agent_query", ""),
            SpanAttributes.RETRIEVAL.RETRIEVED_CONTEXTS: (
                [ret.update["messages"][-1].content]
                if hasattr(ret, "update") and ret.update.get("messages")
                else []
            ),
        },
    )
    def tool_user_node(state: State) -> Command[Literal["executor"]]:
        query = state.get("agent_query") or state.get("user_query") or ""
        result = tool_agent.invoke({"messages": query})
        last = result["messages"][-1]
        return Command(
            update={"messages": [HumanMessage(content=last.content, name="tool_user")]},
            goto="executor",
        )

    def synthesizer_node(state: State) -> Command[Literal[END]]:
        tool_outputs = [
            m.content
            for m in (state.get("messages") or [])
            if getattr(m, "name", None) == "tool_user"
        ]
        reply = chat_llm.invoke(
            [
                HumanMessage(
                    content=(
                        f"User question: {state.get('user_query', '')}\n\n"
                        f"Tool outputs:\n" + "\n---\n".join(tool_outputs) + "\n\n"
                        "Write a concise, direct answer to the user's question."
                    )
                )
            ]
        )
        answer = reply.content.strip()
        return Command(
            update={
                "final_answer": answer,
                "messages": [HumanMessage(content=answer, name="synthesizer")],
            },
            goto=END,
        )

    workflow = StateGraph(State)
    workflow.add_node("planner", planner_node)
    workflow.add_node("executor", executor_node)
    workflow.add_node("tool_user", tool_user_node)
    workflow.add_node("synthesizer", synthesizer_node)
    workflow.add_edge(START, "planner")
    return workflow.compile()
