# Argus | LangGraph

Review a small Git diff in a terminal. Start with one pass and then trace how the reviewer can request one more piece of evidence. This exercise never executes code from the diff or posts a review.

## Run from the extracted project root

Use Python 3.12 with uv. The first sync downloads dependencies. The fake run needs no keys or model server.

```powershell
uv sync --locked
uv run python -m argus.pra --provider fake
uv run python -m argus.pra --provider fake --calls 2
uv run pytest -q
```

The built-in diff removes an empty-input guard. The scripted model requests the API contract in two-call mode, then reports the division-by-zero regression. It has no ability to review arbitrary code. Its token and latency counts are zero.

## Use a real local model

Leave Ollama running. If needed, download the weights with `ollama pull qwen2.5-coder:3b`.

```powershell
uv run python -m argus.pra --provider ollama --calls 2
uv run python -m argus.pra --provider ollama --diff examples/average.diff --context examples/context.txt --calls 2
```

Supply a short UTF-8 patch and optional plain text context. To try your own unstaged change from a Git working tree, use `git diff --output=review.diff -- path/to/file.py` and pass the resulting path to --diff. Choose files without secrets. Inputs are capped at 4000 and 1500 characters respectively. Character limits are only an approximation of the token budget. Shorten the input if the context window is exceeded. The server is fixed to loopback. Keep the local model tag unchanged. No API key is needed.

## Learn by tracing

1. Open `src/argus/pra/loop.py`. Find where execution starts, returns to perception and stops.
2. Open `src/argus/pra/steps.py`. Each function returns only the fields it changes. Inspect State, then initial, perceive, reason and act.
3. Set a breakpoint in perceive and run the two-call demo. On the first visit, observation is empty. The prompt omits the supplied context. On the second, the prompt contains the observation returned by act.
4. Read `src/argus/pra/__main__.py` to see the scripted decision and provider selection. The reusable FakeModel supports custom fixed test replies. DemoModel scripts the built-in example.
5. Change the context and the diff together and run Ollama. It may choose finish on its first call. Compare with the early-finish and repeated-read tests.
6. Exercise: add a second allowed observation called read_tests. Write a test proving the model cannot choose a filesystem path. Keep the total call budget at two.

## Control flow

```mermaid
flowchart TD
    P[Perceive] --> R[Reason]
    R --> A[Act]
    A -->|Allowed context read| P
    A -->|Finish| F[Return findings]
    A -->|Invalid or exhausted| E[Stop with error]
```

The model proposes a JSON action. The runtime validates it and enforces the limit. The caller preloads context into state and only discloses it to the model after an allowed request. The action never opens model-supplied paths.

A completed review can contain zero findings. An invalid response, unavailable context, unsupported quote or exhausted budget is an incomplete review (exit 2). Network failures and incomplete completions raise errors. Verify quoted lines manually. An exact line match cannot establish semantic correctness. Token counts use provider usage if supplied. Latency sums model calls only.

## Supporting infrastructure

The request and response types live in domain/model.py. Settings restrict providers to fake and ollama. dependencies.py constructs the local adapter, which calls the local OpenAI-compatible endpoint with JSON mode. No cloud fallback is configured. The transport test intercepts HTTP with a synthetic response. Tests do not require Ollama.

## Graph exercise

START enters perceive. Each node merges a partial update into the shared state. The conditional edge after act is the equivalent of the Python while condition. The recursion limit protects graph execution separately from the business limit on model calls. No checkpointer is used. Every invocation starts a new review.

To inspect the graph without an API key run

```powershell
uv run python -c "from argus.pra.loop import build_graph; from argus.adapters.fake_model import FakeModel; print(build_graph(FakeModel()).get_graph().draw_mermaid())"
```
