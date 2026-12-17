import pytest
from agent.tools import make_tools

def test_wrong_name():
    with pytest.raises(ValueError, match="Invalid name"):
        make_tools("anything")["prepare_job"]("../evil")
