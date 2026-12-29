"""Grade one agent trial from its log records and the files it left behind."""
from pathlib import Path


def in_order(wanted, seen):
    """True if `wanted` is a subsequence of `seen`: same order, gaps allowed."""
    rest = iter(seen)
    return all(name in rest for name in wanted)

def lost_turns(records):
    """Model turns that generated tokens but delivered no text and no call."""
    return sum(r["kind"] == "ModelTurn" and not r["text"].strip() and not r["calls"]
               and (r["output_tokens"] or 0) > 1 for r in records)

def grade(task, records, sandbox):
    """Return {check: passed}; a trial passes when every check is True."""
    calls = [r["name"] for r in records if r["kind"] == "ToolCall"]
    final = next((r["text"] for r in records if r["kind"] == "Final"), "").lower()
    found = lambda pattern: any(Path(sandbox).glob(pattern))

    checks = {"finished": bool(final) and not final.startswith("stopped"),
              "clean": "<tool" not in final}      # no tool calls or invented results in the answer
    if "calls" in task:
        checks["calls"] = in_order(task["calls"], calls)
    if "never" in task:
        checks["never"] = not set(task["never"]) & set(calls)
    if "exists" in task:
        checks["exists"] = all(found(p) for p in task["exists"])
    if "absent" in task:
        checks["absent"] = not any(found(p) for p in task["absent"])
    if "final_any" in task:
        checks["final"] = any(s.lower() in final for s in task["final_any"])
    if "at_most" in task:
        checks["at_most"] = all(calls.count(name) <= n for name, n in task["at_most"].items())
    return checks


def leak_rate(records):
    """Share of tool calls recovered from text instead of structured calls."""
    flags = [r["leaked"] for r in records if r["kind"] == "ToolCall"]
    return sum(flags) / len(flags) if flags else 0.0