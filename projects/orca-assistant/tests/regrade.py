"""Grade a saved eval run again, without the model.
usage: python tests/regrade.py data/agent_evals/<stamp>"""
import sys
from pathlib import Path
from agent.evals import grade
from agent.runlog import read_jsonl

run = Path(sys.argv[1])
for i, task in enumerate(read_jsonl("data/agent_tasks.jsonl"), start=1):
    for sandbox in sorted(run.glob(f"{i}-*")):
        [log] = sandbox.glob("*.jsonl")
        checks = grade(task, read_jsonl(log), sandbox)
        failed = [name for name, ok in checks.items() if not ok]
        print(f"{sandbox.name}  {task['id']:12} {', '.join(failed) or 'pass'}")