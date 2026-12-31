# ORCA assistant

A local assistant for the [ORCA](https://www.faccts.de/orca/) quantum chemistry package.
Ask for a calculation in plain language: it writes the input, runs ORCA after you approve,
and tells you whether the result can be trusted. Everything runs on your machine with
[Ollama](https://ollama.com), without API keys.

## Example

```
$ python -m agent.loop "PBE0 def2-SVP optimisation of benzene.xyz, run it"

-> prepare_job({'name': 'benzene_opt'})
<- Wrote runs/benzene_opt/benzene_opt.inp
Structure: H6 C6, 12 atoms
! pbe0 def2-svp opt rks
...
Run run_orca({'name': 'benzene_opt'})? [y/N] y
<- OK. Final energy: -231.802406619699 a.u
The optimization of benzene using the PBE0 functional and def2-SVP basis set has been completed.
```

## Features

- **Questions about ORCA**, answered from the manual with the sections cited.
- **Inputs from plain language.** The model fills a validated schema and the ORCA Python
  Interface (OPI) writes the file, so the model never writes raw ORCA syntax.
- **An agent that runs calculations.** It checks the structure file, prepares the job folder
  and asks before running ORCA.
- **Honest results.** A run counts as good only if ORCA finished and converged. After a
  failure the agent reports the cause and does not start another calculation.
- **A log of every run**, one JSON line per step.

## Installation

You need Python 3.11 or newer, [Ollama](https://ollama.com), and ORCA 7.0.0 with `orca` on your PATH.

```bash
git clone https://github.com/AndresOrtegaGuerrero/qc-ml-playground.git
cd qc-ml-playground/projects/orca-assistant
pip install -e ".[dev]"
ollama pull qwen2.5:14b
ollama pull nomic-embed-text
```

The assistant looks things up in the ORCA manual, which is not included here. Download the
PDF, save it as `data/raw/orca_6_1_1_manual.pdf`, and build the index once:

```bash
python -m ingest.toc
python -m ingest.extract
python -m ingest.chunk
python -m ingest.index
```

## Usage

Run the commands from `projects/orca-assistant`. Structure files go in `structures/`
(`benzene.xyz` is included), and each job gets its own folder in `runs/`.

```bash
# ask about ORCA
streamlit run app/chat.py

# write an input
python -m agent.loop "Show me the input for a PBE0 def2-SVP single point of benzene.xyz"

# run a calculation
python -m agent.loop "PBE0 def2-SVP optimisation of benzene.xyz, run it"
```

## Project structure

```
app/      Streamlit chat
agent/    tools and the tool-calling loop
inputs/   plain language -> schema -> ORCA input
rag/      search in the manual and answers with sources
ingest/   manual PDF -> searchable index
tests/    unit tests and agent evaluation
```

## Tests

```bash
python -m pytest tests          # unit tests, no ORCA or model needed
python tests/run_agent.py       # full agent evaluation, about 15 minutes
```

The evaluation repeats six tasks three times each, including a refused run, a missing
structure file and two recorded ORCA failures. All pass with `qwen2.5:14b`.

## Limitations

- ORCA runs only on the local machine.
- The agent cannot change an input after a failed run; you need to make a new request.
- The manual index was built with ORCA 6.1.1, while calculations use ORCA 7.0.0.
- The evaluation is small, so check the inputs and results before using them in research.
