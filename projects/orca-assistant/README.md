# ORCA assistant

A junior colleague for ORCA: RAG over the manual (its copy of the book),
an agent that writes and runs inputs (its hands), and a fine-tuned model
(its trained habits). Built in four stages, each usable on its own.

Plan and checklist: [PLAN.md](PLAN.md)

<!-- progress:start -->
**Overall** `██████████░░░░░░░░░░░░░░░░░░░░` 21/66

- Stage 0 — Setup: `████████████████████` 4/4
- Stage 1 — RAG chat: `████████████████████` 7/7
- Stage 2 — Structured input generation: `████████████████████` 6/6
- Stage 3 — Single agent, command line: `█████░░░░░░░░░░░░░░░` 4/15
- Stage 4 — The app (human in the loop): `░░░░░░░░░░░░░░░░░░░░` 0/8
- Stage 5 — RAG techniques lab: `░░░░░░░░░░░░░░░░░░░░` 0/11
- Stage 6 — Frameworks and multi-agent: `░░░░░░░░░░░░░░░░░░░░` 0/6
- Stage 7 — Workflows and cluster: `░░░░░░░░░░░░░░░░░░░░` 0/4
- Stage 8 — Fine-tuning: `░░░░░░░░░░░░░░░░░░░░` 0/5
<!-- progress:end -->

## Layout
    orca-assistant/
      ingest/     pdf → chunks → chromadb
      rag/        retrieve + answer
      inputs/     pydantic schema + template + validator
      agent/      tools + agent loop
      app/        streamlit chat
      data/       raw/ (git-ignored), eval.jsonl, finetune.jsonl
      tests/

## Stack
Ollama (local LLM + embeddings) · chromadb · Streamlit · pydantic ·
orca_analysis · dyson-orca-tools · mlx-lm (Mac) / peft + bitsandbytes (Colab)


## Stage 1 

RAG eval result baseline shows, (k= chunck size in retrieve):
               k=1     k=3     k=5
page          0.95    0.95    0.95
section       0.60    0.60    0.60
keyword       0.80    0.80    0.80
MISS 9 How to compute quasiresctricted orbitals?

Question 9 is missed due to miss spelling. 