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
  every run is logged as JSONL with timings

## Try it

    streamlit run app/chat.py
    python -m agent.loop "PBE0 def2-SVP optimisation of benzene.xyz, run it"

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

## Approach

This is a learning project, built in stages. Three rules:

- Measure before changing: each technique is scored on a fixed eval set.
- Hand-written first, framework second, then compare.
- Anything the code can decide is taken away from the model.

## Roadmap

- Agent evals and a run log
- Streamlit app with input review before running
- RAG lab: hybrid search, reranking, example bank
- The same agent in Pydantic AI and LangGraph, and as an MCP server
- LoRA fine-tuning: base vs RAG vs tuned

## Requirements

Ollama with `qwen2.5:14b` and `nomic-embed-text`, ORCA 6.1.1 on PATH, `orca-pi`.
The manual PDF is not distributed here; place it in `data/raw/` and run the ingest steps.