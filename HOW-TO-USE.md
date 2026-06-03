# HOW-TO-USE: trulens-starter

Step-by-step guide for setting up, running, swapping providers, and replacing the example agent with your own.

---

## 1. Setup

### 1.1 Python

Requires **Python 3.10–3.13**. Verify:

> **Caveat:** the Snowflake Cortex provider is only supported on Python 3.10–3.12 (TruLens upstream constraint). All other providers work on 3.13.


```powershell
python --version
```

### 1.2 Virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

(On macOS/Linux: `python3 -m venv .venv && source .venv/bin/activate`.)

### 1.3 Configure `.env`

```powershell
Copy-Item .env.example .env
```

Edit `.env` and:

1. Set `TRULENS_PROVIDER` to one of `openai | litellm | bedrock | cortex | google | ollama`.
2. Fill in **only** the credentials for that provider (see § 3).

### 1.4 Install

Install the core + the extras for your chosen provider:

```powershell
pip install -e ".[openai,tools,dev]"
```

Substitute `openai` with `litellm`, `bedrock`, `cortex`, `google`, or `ollama`. Use `.[all]` to install every provider at once.

---

## 2. Run the agent

### 2.1 Single query

```powershell
python -m trulens_starter.app "What is the circumference of a circle with radius 7?"
```

This prints the final answer, then a leaderboard summary. A row is written to `./data/trulens.sqlite`.

### 2.2 Batch (sample query set)

```powershell
python -m trulens_starter.app --batch
```

Runs the three queries hard-coded in `app.py:SAMPLE_QUERIES`. Edit that list to use your own.

### 2.3 Open the dashboard

```powershell
python -m trulens_starter.dashboard
```

Opens at `http://localhost:8484`. You'll see:

- A **leaderboard** of app versions (one row per `<provider>:<model>` combo).
- A **records** view: each query, its final answer, and the 7 metric scores.
- A **traces** view: drill into the OTEL spans — planner, executor, tool_user (tagged `RETRIEVAL`), synthesizer.

> **First-run note:** LLM-judge evaluations run asynchronously. If metric columns are blank, wait 30-60 seconds and refresh.

---

## 3. Provider configuration

Set **exactly one** `TRULENS_PROVIDER` and fill its block:

### OpenAI / Azure OpenAI

```env
TRULENS_PROVIDER=openai
OPENAI_API_KEY=sk-...
# Azure: also set AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_API_KEY, OPENAI_API_VERSION
```

### Anthropic (via LiteLLM)

```env
TRULENS_PROVIDER=litellm
TRULENS_CHAT_MODEL=anthropic/claude-sonnet-4-6
TRULENS_JUDGE_MODEL=anthropic/claude-sonnet-4-6
ANTHROPIC_API_KEY=sk-ant-...
```

LiteLLM also supports Cohere, Mistral, Groq, etc. — set the model prefix and the corresponding upstream key.

### AWS Bedrock

```env
TRULENS_PROVIDER=bedrock
AWS_REGION=us-east-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
TRULENS_CHAT_MODEL=anthropic.claude-3-sonnet-20240229-v1:0
```

### Snowflake Cortex

```env
TRULENS_PROVIDER=cortex
SNOWFLAKE_ACCOUNT=...
SNOWFLAKE_USER=...
SNOWFLAKE_PASSWORD=...
SNOWFLAKE_WAREHOUSE=...
SNOWFLAKE_DATABASE=...
SNOWFLAKE_SCHEMA=...
SNOWFLAKE_ROLE=...
TRULENS_CHAT_MODEL=mistral-large
```

### Google Gemini

```env
TRULENS_PROVIDER=google
GOOGLE_API_KEY=...
TRULENS_CHAT_MODEL=gemini-1.5-pro
```

### Local (Ollama)

```env
TRULENS_PROVIDER=ollama
OLLAMA_BASE_URL=http://localhost:11434
TRULENS_CHAT_MODEL=llama3.1
```

The Ollama branch uses the HuggingFace classifier-style provider for the judge — a small set of metrics (relevance, groundedness) works; the LLM-judge-based agentic metrics need a real chat model.

---

## 4. Swapping in your real agent

The wiring is intentionally minimal so this is straightforward:

### Step 1 — Replace tools

Edit `src/trulens_starter/tools.py`. Define your tools with `@tool` from `langchain_core.tools`, then update the `TOOLS` list.

### Step 2 — Replace the graph

Edit `src/trulens_starter/agent.py:build_graph()`. Define your own nodes and `StateGraph`. The only TruLens-specific contract:

> **Any node that returns context the LLM later uses (retrieval, tool calls, knowledge lookups) must be decorated with `@instrument(span_type=SpanAttributes.SpanType.RETRIEVAL, ...)` and emit `QUERY_TEXT` + `RETRIEVED_CONTEXTS` attributes.**

The decorator on `tool_user_node` in `agent.py` is the reference pattern. Without it, `Context Relevance` and `Groundedness` will be empty.

Other useful span types:

```python
SpanAttributes.SpanType.GENERATION   # LLM calls
SpanAttributes.SpanType.MCP          # MCP tool calls
SpanAttributes.SpanType.RECORD_ROOT  # explicit top-level boundary
```

### Step 3 — Leave `eval.py` and `app.py` alone

The 7 metrics in `eval.py` are wired to span types and the record I/O — they keep working as long as your graph emits the same span shapes.

### Step 4 — Run

```powershell
python -m trulens_starter.app "<your query>"
python -m trulens_starter.dashboard
```

---

## 5. Comparing versions

Each run tags the record with `app_version = <provider>:<model>`. To run an A/B:

1. Run once with `TRULENS_PROVIDER=openai`.
2. Update `.env` to `TRULENS_PROVIDER=litellm` (or change `TRULENS_CHAT_MODEL`).
3. Run the same query.
4. In the dashboard's leaderboard, you'll see two rows side-by-side.

To compare *your own variants* (different prompts, retrievers, etc.) without changing provider, override `app_version` directly in `app.py`:

```python
tru_recorder = TruGraph(graph, app_name="trulens-starter", app_version="v2-rewritten-prompt", ...)
```

---

## 6. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| `ValueError: Unknown TRULENS_PROVIDER='...'` | Typo in `.env` | Use one of: `openai`, `litellm`, `bedrock`, `cortex`, `google`, `ollama` |
| `ImportError: No module named 'trulens.providers.openai'` | Provider extra not installed | `pip install -e ".[openai]"` (or matching extra) |
| Dashboard says "No records" | App hasn't been run yet, or `TRULENS_DB_URL` differs between `app.py` and `dashboard.py` | Run `python -m trulens_starter.app "..."` first; check `.env` is loaded in both |
| Metric columns are empty | LLM judge is still running (async) | Wait 30-60s, refresh dashboard |
| `Context Relevance` / `Groundedness` always empty | Your tool node isn't emitting `RETRIEVAL` spans | Add the `@instrument` decorator (see § 4 step 2) |
| Dashboard port conflict | Something else on 8484 | `TRULENS_DASHBOARD_PORT=8485` in `.env` |
| `Planner returned invalid JSON` | Model returned prose around the JSON | The `_to_json` helper strips fences; for stricter providers, switch to a more capable `TRULENS_CHAT_MODEL` |
| Tavily web search returns "unavailable" | `TAVILY_API_KEY` not set | Add the key, or remove `web_search` from `TOOLS` |

---

## 7. Follow-ups (not built in this starter)

These are reasonable next steps once the starter runs:

- **Batch evaluation via the `Run` API** — for offline scoring of a pre-collected dataset. See the [TruLens 2.8 docs](https://www.trulens.org/component_guides/evaluation/runs/).
- **Custom feedback functions** — subclass `Provider` to add domain-specific metrics.
- **Guardrails** — wrap the agent with `trulens.core.guardrails` to block low-scoring outputs.
- **Export traces** — TruLens emits OTEL; pipe to Jaeger, Tempo, Datadog, etc.
