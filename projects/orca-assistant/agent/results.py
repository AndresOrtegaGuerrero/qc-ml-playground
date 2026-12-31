from dataclasses import dataclass, field
from typing import Literal

Status = Literal["ok", "retry", "failed", "declined", "repeated"]


@dataclass
class ToolOutput:
    """What a tool hands back: status for the loop, summary for the model, paths for the app."""
    status: Status
    summary: str
    paths: list[str] = field(default_factory=list)

class ToolRetry(ValueError):
    """Raised by a tool when the model can fix the call by changing its arguments."""

def as_output(value) -> ToolOutput:
    if isinstance(value, ToolOutput):
        return value
    if isinstance(value, str):
        return ToolOutput("ok", value)
    raise TypeError(f"a tool must return str or ToolOutput, not {type(value).__name__}")