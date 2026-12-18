import ollama
from agent.tools import make_tools
import inspect, json
from agent.runlog import logged
from agent.events import ToolCall, NeedsApproval, ToolResult, Final

SYSTEM = """ You are an ORCA assistant. Always answer in English.
Structure files (for example water.xyz) are stored in the structures/ folder and are read by the tools.
A request that names a file has a geometry: never ask the user for coordinates, call the tool and let it check the file.
Tools, one call at a time:
- search_manual: questions about keywords and options.
- draft_input: the user wants to see or get an input, nothing is run.
- prepare_job, then run_orca: the user wants a calculation to run.
If a tool returns an error, tell the user what it says.
"""
MODEL = "qwen2.5:14b"

NEEDS_APPROVAL = {"run_orca"}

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


def call_tool(fn, args):
    known = inspect.signature(fn).parameters
    return fn(**{k: v for k, v in args.items() if k in known})


def run_agent(question, model=MODEL, max_steps=6):

    tools_funcs = make_tools(question)
    messages = [
        {"role": "system", "content": SYSTEM}, 
        {"role": "user", "content": question}
    ]

    for _ in range(max_steps):
        msg = ollama.chat(model, messages=messages, tools=list(tools_funcs.values()), options={"temperature": 0.1}).message
        messages.append(msg)

        calls = [(c.function.name, c.function.arguments) for c in msg.tool_calls or []]
        calls = calls or leaked_calls(msg.content or "")

        if not calls:
            yield Final(msg.content)
            return 

        leaked = not msg.tool_calls

        for name, args in calls:
            yield ToolCall(name, args, leaked=leaked)

            if name in NEEDS_APPROVAL and not (yield NeedsApproval(name, args)):
                result = "User declined to run this."  #skip execution
            else:
                try:
                    result = call_tool(tools_funcs[name], args)

                except Exception as e:
                    result = f"Tool error: {e}"

            yield ToolResult(name, str(result))
            messages.append({"role": "tool", "tool_name":name , "content": str(result)})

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