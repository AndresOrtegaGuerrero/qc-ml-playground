import pytest
from agent.loop import run_tool
from agent.results import ToolOutput, ToolRetry

def bad_name(name): raise ToolRetry("Invalid name")
def no_file(name): raise FileNotFoundError("x.xyz is not there")
def forgot_return(name): pass

TOOLS = {f.__name__: f for f in (bad_name, no_file, forgot_return)}

@pytest.mark.parametrize("name, args, status", [
    ("bad_name", {"name": "../evil"}, "retry"),
    ("bad_name", {}, "retry"),                       # missing argument
    ("no_such_tool", {}, "retry"),
    ("no_file", {"name": "x"}, "failed"),
])
def test_errors_get_a_status(name, args, status):
    assert run_tool(TOOLS, name, args).status == status

def test_invented_arguments_are_dropped():
    tools = {"draft": lambda: "! pbe0"}
    assert run_tool(tools, "draft", {"method": "pbe0"}) == ToolOutput("ok", "! pbe0")

def test_our_bug_is_not_hidden():
    with pytest.raises(TypeError, match="must return"):
        run_tool(TOOLS, "forgot_return", {"name": "x"})