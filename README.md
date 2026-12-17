# qc-ml-playground

Repo containing mini projects involving ML/AI and Quantum Chemistry
- `projects/<name>/` — one folder per project, each with its own README


## Projects
- [`projects/orca-assistant`](projects/orca-assistant) — local assistant for ORCA: RAG chat over the 6.1.1 manual with cited sections, input generation through a pydantic schema and the ORCA Python Interface, and a tool-calling agent that prepares and runs jobs. Ollama, chromadb, Streamlit.
- [`projects/FrankensteinGPUStarter`](projects/FrankensteinGPUStarter) — QLoRA fine-tuning of Mistral-7B on Colab (warm-up for the assistant's fine-tuning stage).