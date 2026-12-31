"""Run data/agent_tasks.jsonl through the agent and grade every trial: needs Ollama and ORCA.
usage: python tests/run_agent.py [--model qwen2.5:14b] [--trials 3] [--only id]"""
import argparse, json, shutil
from datetime import datetime
from pathlib import Path
from statistics import mean
from agent import tools
from agent.evals import grade, leak_rate, lost_turns
from agent.events import NeedsApproval
from agent.loop import run_agent
from agent.runlog import logged, read_jsonl

ORCA = tools.ORCA

def run_trial(task, model, sandbox):
    """One attempt in a clean folder; returns the log records."""
    tools.RUNS, tools.STRUCTURES = sandbox / "runs", sandbox / "structures"
    tools.ORCA = str(Path(task["orca"]).resolve()) if "orca" in task else ORCA
    tools.STRUCTURES.mkdir(parents=True)
    for name in task["structures"]:
        shutil.copy(Path("structures") / name, tools.STRUCTURES)

    agent = logged(run_agent(task["request"], model), folder=sandbox, task=task["id"], model=model)
    reply = None
    try:
        while True:
            event = agent.send(reply)
            reply = task["approve"] if isinstance(event, NeedsApproval) else None
    except StopIteration:
        pass                                    # the agent finished
    except Exception as e:
        print(f"  crashed: {e!r}")              # already logged as an "error" record

    [log] = sandbox.glob("*.jsonl")
    return read_jsonl(log)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", default="qwen2.5:14b")
    ap.add_argument("--trials", type=int, default=3)
    ap.add_argument("--only")
    args = ap.parse_args()

    out = Path("data/agent_evals") / f"{datetime.now():%Y%m%d-%H%M%S}"
    for i, task in enumerate(read_jsonl(Path("data/agent_tasks.jsonl")), start=1):
        if args.only and task["id"] != args.only:
            continue
        passes, lost, failed, leaks, secs = 0, 0, set(), [], []
        for n in range(1, args.trials + 1):
            sandbox = out / f"{i}-{n}"
            print(f"  {task['id']} trial {n}/{args.trials} ...", flush=True)
            records = run_trial(task, args.model, sandbox)
            checks = grade(task, records, sandbox)
            passes += all(checks.values())
            failed |= {name for name, ok in checks.items() if not ok}
            lost += lost_turns(records)
            leaks.append(leak_rate(records))
            secs.append(records[-1]["t"])
        print(f"{i} {task['id']:12} {task['kind']:10} {passes}/{args.trials}  "
                f"leak {mean(leaks):.2f}  lost {lost}  {mean(secs):4.0f} s  {', '.join(sorted(failed))}")
    print(f"\nlogs and job folders: {out}/<task>-<trial>/")


if __name__ == "__main__":
    main()