import json, time
from dataclasses import asdict
from datetime import datetime
from pathlib import Path
from uuid import uuid4
from agent.events import NeedsApproval


RUNS = Path(__file__).parents[1]/"data"/"agent_runs"
def read_jsonl(path):
    """One dict per line of a JSONL file."""
    return [json.loads(line) for line in Path(path).read_text().splitlines() if line.strip()]


def logged(agent, folder= RUNS, **meta):
    """Pass the agent's events thorugh unchange and write one JSON line per event"""

    path = Path(folder) / f"{datetime.now():%Y%m%d-%H%M%S}-{uuid4().hex[:6]}.jsonl"
    path.parent.mkdir(parents=True, exist_ok=True)
    t0 = time.perf_counter()

    def write(kind, **data):
        record = {"t": round(time.perf_counter()-t0, 3), "kind": kind, **data}
        with path.open("a") as f:
            f.write(json.dumps(record, default=str) + "\n")

    write("request", started=datetime.now().isoformat(timespec="seconds"), **meta)
    reply = None
    while True:
        try:
            event = agent.send(reply)                  # send(None) is next()
        except StopIteration:
            return
        except Exception as e:
            write("error", text=repr(e))
            raise
        write(type(event).__name__, **asdict(event))
        reply = yield event                            # hand on, wait for the consumer
        if isinstance(event, NeedsApproval):
            write("approval", approved=bool(reply))