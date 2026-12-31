import json
from types import SimpleNamespace as NS
from agent import loop
from agent.events import ModelTurn, ToolCall, NeedsApproval, Final
from agent.runlog import logged
from agent.results import ToolOutput

def test_declined_run(monkeypatch, tmp_path):
    call = NS(function=NS(name="run_orca", arguments={"name": "water"}))
    replies = iter([NS(tool_calls=[call], content=""), NS(tool_calls=None, content="Not run.")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    monkeypatch.setattr(loop.ollama, "chat", lambda *a, **k: NS(message=next(replies), **usage))

    agent = logged(loop.run_agent("run water"), folder=tmp_path)
    assert isinstance(next(agent), ModelTurn)
    assert isinstance(next(agent), ToolCall)
    assert isinstance(next(agent), NeedsApproval)
    assert "declined" in agent.send(False).text
    assert isinstance(next(agent), ModelTurn)
    assert isinstance(next(agent), Final)

    [path] = tmp_path.glob("*.jsonl")
    records = [json.loads(line) for line in path.read_text().splitlines()]
    assert [r["kind"] for r in records] == [
        "request", "ModelTurn", "ToolCall", "NeedsApproval", "approval", "ToolResult", "ModelTurn", "Final"]
    assert records[4]["approved"] is False

def test_empty_reply_is_retried(monkeypatch):
    replies = iter([NS(tool_calls=None, content=""), NS(tool_calls=None, content="Here it is.")])
    usage = {"prompt_eval_count": 100, "eval_count": 44, "done_reason": "stop"}
    sent = []
    def chat(model, messages, **kwargs):
        sent.append(messages[-1])
        return NS(message=next(replies), **usage)
    monkeypatch.setattr(loop.ollama, "chat", chat)

    events = list(loop.run_agent("show me the input"))
    assert [type(e).__name__ for e in events] == ["ModelTurn", "ModelTurn", "Final"]
    assert events[-1].text == "Here it is."
    assert sent[1]["content"] == loop.RETRY

def test_one_call_per_turn(monkeypatch):
    two = [NS(function=NS(name=n, arguments={"name": "x"})) for n in ("prepare_job", "run_orca")]
    replies = iter([NS(tool_calls=two, content="I prepare it and then I run it."),
                    NS(tool_calls=None, content="The file is missing.")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    sent = []
    def chat(model, messages, **kwargs):
        sent.append(list(messages))
        return NS(message=next(replies), **usage)
    monkeypatch.setattr(loop.ollama, "chat", chat)
    monkeypatch.setattr(loop, "make_tools", lambda q: {"prepare_job": lambda name: "file not found"})

    events = list(loop.run_agent("run x"))
    assert events[0].calls == 2                                                      # what the model asked
    assert [e.name for e in events if isinstance(e, ToolCall)] == ["prepare_job"]    # what we ran
    assert "run" not in json.dumps(sent[1][2:])                                      # what the model reads 
    
    
def test_refusal_ends_tool_use(monkeypatch):
    call = NS(function=NS(name="run_orca", arguments={"name": "water"}))
    replies = iter([NS(tool_calls=[call], content=""), NS(tool_calls=None, content="Not run. What next?")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    offered = []
    def chat(model, tools, **kwargs):
        offered.append(len(tools))
        return NS(message=next(replies), **usage)
    monkeypatch.setattr(loop.ollama, "chat", chat)

    agent = loop.run_agent("run water")
    while not isinstance(next(agent), NeedsApproval):
        pass
    assert agent.send(False).text == loop.DECLINED
    assert isinstance(list(agent)[-1], Final)
    assert offered == [4, 0]        
    
def test_repeated_call_is_not_run(monkeypatch):
    again = NS(function=NS(name="prepare_job", arguments={"name": "x"}))
    replies = iter([NS(tool_calls=[again], content=""), NS(tool_calls=[again], content=""),
                    NS(tool_calls=None, content="x.xyz is missing.")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    offered, ran = [], []
    def chat(model, tools, **kwargs):
        offered.append(len(tools))
        return NS(message=next(replies), **usage)
    monkeypatch.setattr(loop.ollama, "chat", chat)
    monkeypatch.setattr(loop, "make_tools", lambda q: {"prepare_job": lambda name: ran.append(name) or "file not found"})

    events = list(loop.run_agent("run x"))
    assert ran == ["x"]                             # asked twice, run once
    assert offered == [1, 1, 0]                     # then only an answer is possible
    assert events[-1].text == "x.xyz is missing."                                      # what the model reads
    assert "file not found" in events[-3].text      # the first result again

def test_call_in_text_comes_first(monkeypatch):
    text = 'I prepare and run.\n{"name": "prepare_job", "arguments": {"name": "x"}}\n'
    run = NS(function=NS(name="run_orca", arguments={"name": "x"}))
    replies = iter([NS(tool_calls=[run], content=text), NS(tool_calls=None, content="x.xyz is missing.")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    monkeypatch.setattr(loop.ollama, "chat", lambda *a, **k: NS(message=next(replies), **usage))
    monkeypatch.setattr(loop, "make_tools", lambda q: {"prepare_job": lambda name: "file not found"})

    events = list(loop.run_agent("run x"))
    assert events[0].calls == 2
    assert [(e.name, e.leaked) for e in events if isinstance(e, ToolCall)] == [("prepare_job", True)]

def test_failure_withdraws_the_acting_tools(monkeypatch):
    first, again = (NS(function=NS(name="run_orca", arguments={"name": n})) for n in ("x", "x2"))
    replies = iter([NS(tool_calls=[first], content=""), NS(tool_calls=[again], content=""),
                    NS(tool_calls=None, content="The SCF did not converge.")])
    usage = {"prompt_eval_count": 100, "eval_count": 20, "done_reason": "stop"}
    offered, ran = [], []
    def chat(model, tools, **kwargs):
        offered.append([f.__name__ for f in tools])
        return NS(message=next(replies), **usage)
    def run_orca(name):
        ran.append(name)
        return ToolOutput("failed", "SCF did not converge")
    def search_manual(query): return "text"
    monkeypatch.setattr(loop.ollama, "chat", chat)
    monkeypatch.setattr(loop, "make_tools", lambda q: {"search_manual": search_manual, "run_orca": run_orca})

    agent, events, reply = loop.run_agent("run x"), [], None
    while not events or not isinstance(events[-1], Final):
        events.append(agent.send(reply))
        reply = True if isinstance(events[-1], NeedsApproval) else None

    assert ran == ["x"]                                                 # the second name is not run
    assert sum(isinstance(e, NeedsApproval) for e in events) == 1       # and the user is not asked again
    assert offered == [["search_manual", "run_orca"], ["search_manual"], ["search_manual"]]