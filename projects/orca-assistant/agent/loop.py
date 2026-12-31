import ollama
from agent.tools import make_tools
import inspect, json
from agent.runlog import logged
from agent.events import ToolCall, NeedsApproval, ToolResult, Final, ModelTurn
from agent.results import ToolOutput, ToolRetry, as_output

SYSTEM = """ You are an ORCA assistant. Always answer in English.
Structure files (for example water.xyz) are stored in the structures/ folder and are read by the tools.
A request that names a file has a geometry: never ask the user for coordinates, call the tool and let it check the file.
Tools, one call at a time:
- search_manual: questions about keywords and options.
- draft_input: the user wants to see or get an input, nothing is run.
- prepare_job, then run_orca: the user wants a calculation to run.
If a tool returns an error, tell the user what it says.
"""

REPEATED = ("You already made this exact call, so it was not run again. "
            "Answer the user now, in plain text and without tool calls: "
            "say what the result below means and what you need from them.\n"
            "Result: ")

RETRY = ("Your last reply was lost: it was empty, or its tool call was not valid JSON. "
         "Write it again. Use only the arguments that the tool declares; "
         'for a tool without arguments write "arguments": {}.')

DECLINED = ("The user declined this and it was not run. "
            "Say what is ready and ask the user what to change.")

MODEL = "qwen2.5:14b"

NEEDS_APPROVAL = {"run_orca"}
ACTS = {"prepare_job", "run_orca"} 
OPTIONS = {"temperature": 0.1, "num_predict": 1024} 

def leaked_calls(text):
    """Tool calls the model wrote as text instead of structured calls."""
    calls = []
    for line in text.splitlines():
        try:
            d = json.loads(line)
        except json.JSONDecodeError:
            continue
        if isinstance(d, dict) and {"name", "arguments"} <= d.keys():
            calls.append((d["name"], d["arguments"]))
    return calls


def run_tool(tools, name, args) -> ToolOutput:
    """Run one tool call and say how it ended. A wrong return type is our bug, so it raises."""
    if name not in tools:
        return ToolOutput("retry", f"Tool error: no tool {name!r}. Available: {', '.join(tools)}")

    signature = inspect.signature(tools[name])
    try:
        args = {k: v for k, v in args.items() if k in signature.parameters}
        signature.bind(**args)                            # missing arguments show up here, before running
    except (TypeError, AttributeError) as e:
        return ToolOutput("retry", f"Tool error: {e}")

    try:
        value = tools[name](**args)
    except ToolRetry as e:
        return ToolOutput("retry", f"Tool error: {e}")
    except Exception as e:
        return ToolOutput("failed", f"Tool error: {e}")
    return as_output(value)  


def run_agent(question, model=MODEL, max_steps=6):

    tools_funcs = make_tools(question)
    messages = [
        {"role": "system", "content": SYSTEM}, 
        {"role": "user", "content": question}
    ]

    allowed, seen = dict(tools_funcs), {}
    for _ in range(max_steps):
        
        reply = ollama.chat(model, messages=messages, tools=list(allowed.values()), options=OPTIONS)
        msg = reply.message
        messages.append(msg)

        calls = [(c.function.name, c.function.arguments) for c in msg.tool_calls or []]
        
        in_text = leaked_calls(msg.content or "") if allowed else []
        calls = in_text + calls                           # the text comes before the structured calls

        yield ModelTurn(msg.content or "", len(calls), reply.prompt_eval_count, reply.eval_count, reply.done_reason)

        if not calls and not (msg.content or "").strip():
            messages[-1] = {"role": "user", "content": RETRY}     # replaces the empty reply
            continue

        if not calls:
            yield Final(msg.content)
            return 

        leaked = bool(in_text)

        calls = calls[:1]                                 # one action, then let the model read the result
        name, args = calls[0]
        messages[-1] = {"role": "assistant", "content": "",   # the history must show only what ran
                        "tool_calls": [{"function": {"name": name, "arguments": args}}]}
        
        for name, args in calls:
            yield ToolCall(name, args, leaked=leaked)
            call = (name, json.dumps(args, sort_keys=True))
            if call in seen:
                result = ToolOutput("repeated", REPEATED + seen[call])
            elif name in NEEDS_APPROVAL & allowed.keys() and not (yield NeedsApproval(name, args)):
                result = ToolOutput("declined", DECLINED)
            else:
                result = run_tool(allowed, name, args)

            if result.status in ("declined", "repeated"):
                allowed = {}                                      # it can only answer
            elif result.status == "failed":
                allowed = {n: f for n, f in allowed.items() if n not in ACTS}

            seen[call] = result.summary
            yield ToolResult(name, result.summary, result.status, result.paths)
            messages.append({"role": "tool", "tool_name": name, "content": result.summary})

    yield Final("Stopped: step budget exhausted")


def cli(question, model=MODEL):
    agent = logged(run_agent(question, model), question=question, model=model)
    event = next(agent) 
    while True:
        reply = None
        match event:

            case ToolCall(name, args):
                print(f"-> {name}({args})")

            case NeedsApproval(name, args):
                reply = input(f"Run {name}({args})? [y/N] ").lower() == "y"

            case ToolResult(_, text):
                print(f"<- {text[:500]}")

            case Final(text):
                print(text)
                break
        event = agent.send(reply) # answer or None , get next event


if __name__ == "__main__":
    import sys
    cli(" ".join(sys.argv[1:]))