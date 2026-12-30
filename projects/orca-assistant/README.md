# ORCA assistant

A local assistant for the ORCA quantum chemistry package: it answers questions
from the manual, writes input files from a plain-language request, and runs them.
Everything runs on your machine (Ollama), no API keys.

## What it can do today

- **Answer questions about ORCA** with retrieval over the ORCA 6.1.1 manual and
  cited sections (`rag/`, Streamlit chat in `app/chat.py`).
- **Write an ORCA input from a request.** The model fills a small pydantic schema;
  the input text is built and validated by the official ORCA Python Interface (OPI),
  so the model never writes raw input syntax (`inputs/`).
- **Act as an agent with tools** (`agent/`): search the manual, draft an input,
  prepare a job folder from an xyz file in `structures/`, and run ORCA locally
  after asking for approval.
- **Log and measure the agent**: every run is a JSONL transcript; a small eval repeats
  fixed tasks and grades the files on disk, the tool calls and the answer.

## Try it

    streamlit run app/chat.py
    python -m agent.loop "PBE0 def2-SVP optimisation of benzene.xyz, run it"
    python tests/run_agent.py --trials 3

## How it is built

    ingest/   manual PDF -> pages -> layout-aware chunks -> chromadb
    rag/      retrieve, grounded answer, retrieval eval
    inputs/   request -> pydantic schema -> OPI -> .inp
    agent/    tools, and a tool-calling loop that yields events
    app/      Streamlit chat
    tests/    schema, tool and loop tests; request eval set


##  Results so far

RAG eval result baseline shows, (k= chunck size in retrieve):
               k=1     k=3     k=5
page          0.95    0.95    0.95
section       0.60    0.60    0.60
keyword       0.80    0.80    0.80
MISS 9 How to compute quasiresctricted orbitals?

Question 9 is missed due to miss spelling. 

### Agent eval

Four tasks, 3 trials each, `qwen2.5:14b`:

| Task | First version | Now | What fixed it |
|---|---|---|---|
| Run a calculation | 3/3 | 3/3 | |
| User declines the run | 1/3 | 3/3 | no tools after a refusal |
| Structure file missing | 0/3 | 3/3 | one call per turn, no identical repeats |
| Only show the input | 0/3 | 3/3 | ask again when a reply is lost |

The model is the same in both columns: only the loop around it changed.
Three trials per task is a small sample, so rare failures can still exist.

The same loop with a reasoning model (the ORCA input is still written by `qwen2.5:14b`):

| Agent model | Passed | Time for the 12 trials | Tokens per trial |
|---|---|---|---|
| `qwen2.5:14b` | 12/12 | 10 min | about 250 |
| `qwen3:14b` | 12/12 | 27 min | about 900 |

## Approach

This is a learning project, built in stages. Three rules:

- Measure before changing: each technique is scored on a fixed eval set.
- Hand-written first, framework second, then compare.
- Anything the code can decide is taken away from the model.

## Roadmap

- Typed tool results, input check and output parsing
- Streamlit app with input review before running
- RAG lab: hybrid search, reranking, example bank
- The same agent in Pydantic AI and LangGraph, and as an MCP server
- LoRA fine-tuning: base vs RAG vs tuned

## Requirements

Ollama with `qwen2.5:14b` and `nomic-embed-text`, ORCA 7.0.0 on PATH, `orca-pi`.
The manual PDF is not distributed here; place it in `data/raw/` and run the ingest steps.