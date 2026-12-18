import json
from types import SimpleNamespace as NS
from agent import loop
from agent.events import ToolCall, NeedsApproval, Final
from agent.runlog import logged

def test_declined_run(monkeypatch, tmp_path):
    call = NS(function=NS(name="run_orca", arguments={"name": "water"}))
    replies = iter([NS(tool_calls=[call], content=""), NS(tool_calls=None, content="Not run.")]) # two fake responses
    monkeypatch.setattr(loop.ollama, "chat", lambda *a, **k: NS(message=next(replies))) 

  
    agent = logged(loop.run_agent("run water"), folder=tmp_path)
    assert isinstance(next(agent), ToolCall)
    assert isinstance(next(agent), NeedsApproval)
    assert "declined" in agent.send(False).text
    assert isinstance(next(agent), Final)

    [path] = tmp_path.glob("*.jsonl")                      # exactly one log file
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r["kind"] for r in records] == [
        "request", "ToolCall", "NeedsApproval", "approval", "ToolResult", "Final"]
    assert records[3]["approved"] is False