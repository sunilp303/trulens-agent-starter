"""Entrypoint: build the agent, wrap with TruLens, run a query (or a batch)."""

from __future__ import annotations

import argparse
import pathlib
import sys

from langchain_core.messages import HumanMessage

from .agent import build_graph
from .config import load_config
from .eval import build_feedbacks
from .providers import get_providers

SAMPLE_QUERIES = [
    "What is the circumference of a circle with radius 7?",
    "What is the current market cap of Microsoft?",
    "What is 17% of 2348, and how does that compare to half of 800?",
]


def _ensure_db_dir(db_url: str) -> None:
    if db_url.startswith("sqlite:///"):
        path = pathlib.Path(db_url.removeprefix("sqlite:///"))
        path.parent.mkdir(parents=True, exist_ok=True)


def run(queries: list[str]) -> None:
    from trulens.apps.langgraph import TruGraph
    from trulens.core.database.connector.default import DefaultDBConnector
    from trulens.core.session import TruSession

    cfg = load_config()
    _ensure_db_dir(cfg.db_url)

    chat_llm, judge = get_providers(cfg.provider, cfg.chat_model, cfg.judge_model)

    session = TruSession(connector=DefaultDBConnector(database_url=cfg.db_url))

    graph = build_graph(chat_llm)
    tru_recorder = TruGraph(
        graph,
        app_name="trulens-starter",
        app_version=cfg.app_version,
        feedbacks=build_feedbacks(judge),
    )

    for q in queries:
        print(f"\n=== Query: {q}")
        state = {"messages": [HumanMessage(content=q)], "user_query": q, "current_step": 1}
        with tru_recorder as recording:
            result = graph.invoke(state)
        print(f"Answer: {result.get('final_answer', '(no final_answer set)')}")

    print("\n=== Leaderboard ===")
    print(session.get_leaderboard())
    print(f"\nDashboard: `python -m trulens_starter.dashboard` (port {cfg.dashboard_port})")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="TruLens starter — run the agent.")
    parser.add_argument("query", nargs="?", help="Question to ask the agent.")
    parser.add_argument(
        "--batch",
        action="store_true",
        help="Run the built-in sample query set instead of a single query.",
    )
    args = parser.parse_args(argv)

    if args.batch:
        run(SAMPLE_QUERIES)
        return 0
    if not args.query:
        parser.error("Pass a query or use --batch.")
    run([args.query])
    return 0


if __name__ == "__main__":
    sys.exit(main())
