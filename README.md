# trulens-starter

A runnable starter for evaluating a tool-calling LangGraph agent with [TruLens](https://www.trulens.org/). Provider-agnostic: switch between OpenAI, Anthropic (via LiteLLM), Bedrock, Snowflake Cortex, Gemini, or Ollama with a single `.env` var.

> **What you get:** a working planner → executor → tool-user agent, instrumented with OpenTelemetry spans, scored by 7 TruLens metrics (RAG Triad + 4 agentic), viewable in the TruLens dashboard.
>
> **What you do with it:** replace `build_graph()` in `agent.py` with your real agent. Keep the rest.

## Inputs / outputs

| | |
|---|---|
| **Input** | A natural-language query (CLI arg or `--batch`) + `.env` with provider credentials |
| **Output** | Final answer printed to stdout, OTEL traces + LLM-judge scores written to SQLite at `./data/trulens.sqlite`, viewable in the dashboard at `localhost:8484` |

## Architecture

```mermaid
flowchart LR
    U[User query] --> APP[app.py]
    APP --> TG[TruGraph wrapper]
    TG --> G[LangGraph]
    G --> P[planner]
    P --> E[executor]
    E --> T[tool_user @instrument]
    T --> E
    E --> S[synthesizer]
    T -. spans .-> DB[(SQLite)]
    E -. spans .-> DB
    S -. spans .-> DB
    DB --> DASH[TruLens dashboard]
```

## Project structure

```
trulens/
├── README.md
├── HOW-TO-USE.md
├── LICENSE
├── Makefile
├── .gitignore
├── .env.example
├── pyproject.toml
├── src/trulens_starter/
│   ├── __init__.py
│   ├── config.py          # .env → typed Config
│   ├── providers.py       # factory: chat LLM + TruLens judge for the chosen provider
│   ├── tools.py           # example tools (calculator, web_search) — replace with yours
│   ├── agent.py           # LangGraph agent, @instrument on the tool node
│   ├── eval.py            # 7 Metric objects (RAG Triad + 4 agentic evaluators)
│   ├── app.py             # entrypoint: wires session, runs query, prints leaderboard
│   └── dashboard.py       # `trulens.dashboard.run_dashboard`
└── tests/test_smoke.py    # imports, config, provider factory wiring
```

## Quick start

```powershell
# 1. Configure
Copy-Item .env.example .env
# Edit .env: set TRULENS_PROVIDER and the matching API key.

# 2. Install (provider-specific extras)
pip install -e ".[openai,tools,dev]"
# Or: pip install -e ".[litellm,tools,dev]"  for Anthropic via LiteLLM
# Or: pip install -e ".[all]"                for every provider

# 3. Run
python -m trulens_starter.app "What is the current market cap of Microsoft?"

# 4. View results
python -m trulens_starter.dashboard
# Open http://localhost:8484
```

If you have GNU `make`, the equivalent commands are:

```bash
make install PROVIDER=openai
make run Q="What is the current market cap of Microsoft?"
make dashboard
```

After a query runs, the leaderboard view shows your app version alongside metric scores:

![TruLens leaderboard](images/Leaderboard.jpg)

## Switching providers

Set `TRULENS_PROVIDER` in `.env` to one of:

| Value | Chat LLM | TruLens judge | Extra to install |
|---|---|---|---|
| `openai` | `ChatOpenAI` | `trulens.providers.openai.OpenAI` | `.[openai]` |
| `litellm` | `ChatLiteLLM` (Anthropic, etc.) | `trulens.providers.litellm.LiteLLM` | `.[litellm]` |
| `bedrock` | `ChatBedrock` | `trulens.providers.bedrock.Bedrock` | `.[bedrock]` |
| `cortex` | `ChatSnowflakeCortex` | `trulens.providers.cortex.Cortex` | `.[cortex]` |
| `google` | `ChatGoogleGenerativeAI` | `trulens.providers.google.Google` | `.[google]` |
| `ollama` | `ChatOllama` (local) | `trulens.providers.huggingface.Huggingface` | `.[ollama]` |

App version is auto-tagged `<provider>:<model>` so each run is comparable in the dashboard.

## What gets measured

- **RAG Triad** — `Answer Relevance`, `Context Relevance`, `Groundedness`. Scored against `RETRIEVAL` spans emitted by the `tool_user` node.
- **Agentic** — `Plan Quality`, `Plan Adherence`, `Execution Efficiency`, `Logical Consistency`. Scored against the full trace.

See `src/trulens_starter/eval.py` for the wiring.

## Next steps

- Replace `tools.py` and the nodes in `agent.py` with your real agent.
- Keep the `@instrument(span_type=SpanAttributes.SpanType.RETRIEVAL, ...)` decorator on any function that returns context to the LLM — that's what feeds the RAG Triad metrics.
- See `HOW-TO-USE.md` for a step-by-step walkthrough and troubleshooting.

## License

MIT — see `LICENSE`.
