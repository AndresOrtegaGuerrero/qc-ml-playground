from types import SimpleNamespace as NS
from agent import loop
from agent.events import ToolCall, NeedsApproval, Final

def test_declined_run(monkeypatch):
    call = NS(function=NS(name="run_orca", arguments={"name": "water"}))
    replies = iter([NS(tool_calls=[call], content=""), NS(tool_calls=None, content="Not run.")]) # two fake responses
    monkeypatch.setattr(loop.ollama, "chat", lambda *a, **k: NS(message=next(replies))) 


    agent = loop.run_agent("run water")
    assert isinstance(next(agent), ToolCall)
    assert isinstance(next(agent), NeedsApproval)
    assert "declined" in agent.send(False).text
    assert isinstance(next(agent), Final)