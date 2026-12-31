import pytest
from agent.results import ToolOutput, as_output

def test_plain_text_is_ok():
    assert as_output("some text") == ToolOutput("ok", "some text", [])

def test_tool_output_is_not_wrapped():
    out = ToolOutput("failed", "ORCA stopped", ["runs/x/x.out"])
    assert as_output(out) is out

def test_paths_are_not_shared():
    a, b = ToolOutput("ok", "a"), ToolOutput("ok", "b")
    a.paths.append("x.out")
    assert b.paths == []

@pytest.mark.parametrize("value", [None, {"energy": -231.8}])
def test_other_types_are_a_bug(value):
    with pytest.raises(TypeError, match="must return str or ToolOutput"):
        as_output(value)