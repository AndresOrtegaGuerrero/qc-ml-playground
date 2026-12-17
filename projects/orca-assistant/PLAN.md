# ORCA assistant — plan

A Streamlit app that answers ORCA questions, writes inputs from a description or an
uploaded xyz, runs them, and analyses the results (orca_analysis, dyson-orca-tools).
It is also a learning portfolio: every stage teaches one family of techniques and
leaves a measurable result behind.

Tick a box (`- [x]`), then run `python tools/progress.py` from the repo root.
Only `## ` headings are counted as stages, so keep notes under `###`.

### Resume here (updated 2026-11-16)

**Current stage: 3 — single agent on the command line.** Stages 0–2 are closed.

- Environment: conda env `quantum-ml`; Ollama running (`qwen2.5:14b` chat, `nomic-embed-text`
  embeddings); ORCA 6.1.1 on PATH; OPI from the fork in `~/Documents/Software/opi`.
- Run from `projects/orca-assistant/`: `python -m agent.loop "PBE0 def2-SVP opt of water: O 0 0 0, ..."`
- Works today: `search_manual`, `write_input`, `run_orca` (local, approval prompt) and a
  hand-written loop with a step budget. A water optimisation ran end to end.
- Fixed on 2026-11-16: `write_input` is bound to the user's words through the `make_tools(request)`
  closure, so the model only supplies the job name.
- Known weakness: qwen2.5:14b sometimes writes its tool calls as text (damaged `<tool_call>` marker,
  seen when it emits two calls in one turn). The loop recovers them with `leaked_calls`. Adding
  "one tool at a time" to the system prompt did not change it (single trial, 2026-11-16).
  To do in 3.9: print which route each call took (structured / recovered) and report the leak
  rate over repeated runs; compare models on it.
- Next three steps, in order: **3.1** hand-off closure + result trace, **3.2** structures
  inbox, **3.3** loop as an event generator. Details in Stage 3 below.
- Working mode: one step per session; Andrés writes the code, Claude proposes and explains.

### Architecture (target)

    app/       Streamlit: chat, input review, run monitor, results     (Stage 4)
    agent/     loop (events) + tools; later framework ports           (Stages 3, 6)
    inputs/    request -> schema (pydantic) -> OPI -> .inp            (Stage 2, done)
    rag/       retrieve / answer / eval; technique variants           (Stages 1, 5)
    ingest/    pdf -> pages -> chunks -> chromadb                     (Stage 1, done)
    workflows/ fixed multi-step recipes, cluster backend              (Stage 7)
    data/      eval sets, examples, run logs
    runs/<job>/   one folder per calculation (git-ignored)
    structures/   xyz inbox (git-ignored)

One rule keeps this growable: **the UI never calls a tool and a tool never prints.**
The loop yields events; the CLI and Streamlit are two consumers of the same events.

### Where each concept is learned

| Concept | Stage | Evidence it leaves |
|---|---|---|
| Chunking, embeddings, grounded answers | 1 | retrieval hit-rate table |
| Constrained decoding, validation + retry | 2 | dev-set score, stage write-up |
| Tool calling, agent loop, tool contracts, approval | 3 | agent eval score, demo transcript |
| Human-in-the-loop UI, streaming, session state | 4 | the app |
| Hybrid search, reranking, query rewriting, dynamic few-shot | 5 | ablation table |
| Frameworks, multi-agent, MCP, tracing | 6 | same eval, three implementations |
| Workflow vs agent, long-running jobs, AiiDA | 7 | Dyson workflow demo |
| LoRA fine-tuning, base vs RAG vs tuned | 8 | comparison table |

Stages 0–4 are a line. Stages 5–8 are independent tracks: pick by what you want to learn next.

### Rules of the project

- Measure before changing: every technique is a row in a table, scored on a fixed eval set.
- Hand-written first, framework second, then compare. The comparison is the portfolio piece.
- Decisions the code can make are taken away from the model (Stage 2 lesson).
- Every stage ends with a short write-up in `docs/` (like `orca-assistant-stage2.md`).

## Stage 0 — Setup
- [x] Folder layout, conda env `quantum-ml`, project installable (`pyproject.toml`)
- [x] Ollama with a chat model and `nomic-embed-text`
- [x] ORCA 6.1.1 manual PDF in `data/raw/` (1655 pages), bookmarks to `data/toc.json` (`ingest/toc.py`)
- [x] 20 eval questions with the answering page (`data/eval.jsonl`)

## Stage 1 — RAG chat
- [x] PDF to `data/pages.jsonl`, one record per page with TOC section (`ingest/extract.py`)
- [x] Layout-aware chunker, ~500 tokens, boxes never split (`ingest/chunk.py`)
- [x] Embed and store in chromadb (`ingest/index.py`)
- [x] Retriever: top-k by cosine similarity (`rag/retrieve.py`)
- [x] Retrieval eval on the 20 questions (`rag/eval.py`)
- [x] Grounded answer with cited sections, temperature 0 (`rag/answer.py`)
- [x] Streamlit chat with a sources expander (`app/chat.py`)

Open points, moved to Stage 5: the eval has two bugs (so the published numbers are too
optimistic), follow-up questions, multi-hop questions.

## Stage 2 — Structured input generation
- [x] Intent-layer pydantic schema (`inputs/schema/`): header axes, basis sub-model, typed casscf block, generic blocks, `extra`/`raw` hatches
- [x] Adapter: schema to OPI `Input` to `.inp` text (`inputs/adapter.py`); OPI is the catalogue and the second gate
- [x] LLM fills the schema: Ollama `format=`, field guide in the prompt, one example, retry on validation errors (`inputs/generate.py`)
- [x] Schema tests (`tests/test_schema.py`) with the Eve `s9t9` fixture (`data/examples/`)
- [x] Dev set of 10 requests scored by required substrings (`data/requests.jsonl`, `tests/run_requests.py`): 5/10 with qwen2.5:14b
- [x] Write-up: `docs/orca-assistant-stage2.md`

Closed at 5/10 on purpose. What was planned but never written is now placed where it is
needed: the `.inp` round-trip parser (Stage 4 review step, Stage 5 example bank), adapter
tests and the held-out request set (Stage 5), ORCA as the last gate (Stage 3.5).
`raw` is an unchecked hole: `STEOMSOC true` inside `%casscf` passed every gate.

## Stage 3 — Single agent, command line
Goal: one model with tools completes "write, check, run, read the result" reliably and
recovers from one failure. Done when the agent eval (3.9) is at 6/8 or better and the demo (3.10) runs.

- [x] Tool `search_manual` (wraps `retrieve`)
- [x] Tool `write_input`: `generate()` + `render()`, one folder per job in `runs/<name>/`
- [x] Hand-written loop: Ollama tool calling, step budget, tool errors returned to the model (`agent/loop.py`)
- [x] Tool `run_orca` local: subprocess, timeout, approval prompt, final energy or the output tail
- [x] 3.1 Hand-off: `make_tools(request)` closure, so `write_input` gets the user's own words and the model only supplies the job name; print every tool result (`<-`), not only the calls; fix `tests/test_tools.py`
- [ ] 3.2 Structures: `structures/` inbox; `write_input` copies the named file into the job folder; a missing file fails at write time and lists what is available
- [ ] 3.3 Loop as a generator of events (`ToolCall`, `ToolResult`, `NeedsApproval`, `Final`); the CLI consumes them and answers approvals. Removes `input()` from the loop, which is what Stage 4 needs
- [ ] 3.4 Tool results as small typed objects (`status`, `summary`, `paths`) rendered to short text for the model; full output stays on disk (context budget)
- [ ] 3.5 Tool `check_input`: cheapest ORCA gate before a real run (decide: short-timeout run or a no-iteration run); closes the `raw` hole
- [ ] 3.6 Tool `parse_output` via orca_analysis: energies, convergence, roots, warnings as a compact summary
- [ ] 3.7 Tool `dyson_orbitals` via dyson-orca-tools; returns paths of the produced files
- [ ] 3.8 Run log: one JSONL line per run (request, tool calls, results, timings) in `data/agent_runs/`. Feeds the evals, the example bank and fine-tuning
- [ ] 3.9 Agent evals: 8 tasks with the expected tool sequence and an outcome check (`data/agent_tasks.jsonl`, `tests/run_agent.py`); include "geometry missing, must ask" and "user declines the run"
- [ ] 3.10 Demo: "CAS(6,6), 3 roots, Dyson orbital of the first ionisation" plus one failure-recovery case; write-up `docs/orca-assistant-stage3.md`
- [ ] 3.11 Housekeeping: commit PLAN/README/agent/docs/tools (untracked today); `pyproject.toml` (drop `jinja2`, add `orca-pi`); `ingest/toc.py` writes `data/raw/toc.json` but `extract.py` reads `data/toc.json`; README layout text

Known behaviour to measure, not patch by hand: `generate()` adds SCF settings nobody asked
for (water PBE0 opt gets `verytightscf`, `%scf maxiter`); every dev-set run adds `rks`.
Add must-not-contain lists to `data/requests.jsonl`.

## Stage 4 — The app (human in the loop)
Goal: the four user stories work in Streamlit on top of the Stage 3 event loop.

- [ ] Chat page driven by the agent loop; tool calls and results shown as collapsible steps (`st.status`)
- [ ] Review step: generated input shown in an editor with approve / edit / reject; an edited input is parsed back and validated (needs the `.inp` round-trip parser, `inputs/parse.py`)
- [ ] xyz upload into `structures/`, with a 3D preview
- [ ] Run monitor: job list from `runs/`, status, output tail, cancel
- [ ] Results page: `parse_output` summary and plots (orca_analysis, pyscf_plot style); Dyson orbital files listed
- [ ] Conversation memory: follow-up requests ("same but with def2-TZVP") resolved against the last validated `OrcaInput`, not against chat text
- [ ] Settings sidebar: model, k, local/cluster, step budget
- [ ] Short screen recording for the README

## Stage 5 — RAG techniques lab
Goal: one table, one row per technique, same eval set. Add a technique only when a failure asks for it.

- [ ] Fix `rag/eval.py`: slice `results[:k]` (k is ignored today) and use `abs()` on the page distance; re-run the baseline and correct both READMEs
- [ ] Grow the eval set to ~40 questions: keyword lookups, multi-hop (CASCI + QRO guess), questions with no answer in the manual
- [ ] Hybrid retrieval: BM25 + dense, merged with reciprocal rank fusion
- [ ] Cross-encoder reranker on the top 30–50
- [ ] Query rewriting: request to manual-style query; standalone question for follow-ups; decomposition for multi-hop
- [ ] Contextual chunks: prefix each chunk with its section path (and a one-line summary) before embedding
- [ ] Example bank: collection `orca_examples` of (description, validated input) from own `.inp` files and accepted agent runs; retrieved as few-shot in `generate()` instead of the static example
- [ ] Held-out request set (10 new requests, written without looking at runs) and adapter round-trip tests; fix the `lr_casscf` case (ORCA's linear-response CASSCF is the `%mcrpa` block on a one-root `%casscf`)
- [ ] Answer quality: groundedness and citation checks with a judge model on a sample
- [ ] Model row: newer local models (Qwen 3 family) on both eval sets
- [ ] Write-up with the ablation table

## Stage 6 — Frameworks and multi-agent
Goal: the same tools and the same agent eval, implemented three ways, with a comparison.

- [ ] Tracing first: OpenTelemetry spans for model and tool calls (Logfire or Langfuse, local)
- [ ] Port the loop to Pydantic AI: typed tools, structured output, deferred tools for approval
- [ ] Rebuild as a LangGraph graph: write, check, review (`interrupt`), run, parse, report, with a checkpointer
- [ ] Multi-agent: supervisor with specialists (manual expert, input writer, run analyst) and a reviewer that critiques an input before it runs; measure whether it beats the single agent
- [ ] MCP server exposing the tools, usable from Claude Desktop or any MCP client
- [ ] Comparison write-up: lines of code, eval score, latency, what each framework hides

## Stage 7 — Workflows and cluster
Goal: know when a fixed pipeline beats an agent.

- [ ] Fixed workflow as code: optimisation, CASSCF, ionised state, Dyson orbital, plots; the agent only chooses and parameterises it
- [ ] Cluster backend: `submit_job` / `check_job` through AiiDA (aiida-shell or a minimal CalcJob)
- [ ] Long-running jobs: the conversation survives a restart; the agent reports when a job finishes
- [ ] Failure recovery recipes: SCF not converged, wrong multiplicity, active space rotated away

## Stage 8 — Fine-tuning
- [ ] Dataset from the run log and the example bank, chat format (`data/finetune.jsonl`)
- [ ] LoRA on the Mac with mlx-lm (1.5–3B model)
- [ ] QLoRA on Colab (7B, Frankenstein recipe)
- [ ] Eval: base vs RAG vs fine-tuned vs both, on the held-out sets
- [ ] Write-up in `docs/`

### Reading, by stage
- 3: Anthropic, "Building effective agents" (workflow vs agent, tool design): https://www.anthropic.com/engineering/building-effective-agents
- 3/4: Pydantic AI deferred tools (approval as data, not as `input()`): https://pydantic.dev/docs/ai/tools-toolsets/deferred-tools/
- 4/6: LangGraph `interrupt`: https://blog.langchain.com/making-it-easier-to-build-human-in-the-loop-agents-with-interrupt
- 5: "Why RAG complexity should be earned": https://towardsdatascience.com/why-rag-complexity-should-be-earned/
- 5: Anthropic, contextual retrieval: https://www.anthropic.com/news/contextual-retrieval
- 5: ORCA MCRPA section: https://www.faccts.de/docs/orca/6.1/manual/contents/spectroscopyproperties/mcrpa.html
- 6: local models and tool calling, Docker's evaluation: https://www.docker.com/blog/local-llm-tool-calling-a-practical-evaluation/
