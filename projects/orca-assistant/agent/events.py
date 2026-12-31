from dataclasses import dataclass, field 
from agent.results import Status

@dataclass
class ToolCall:
    name: str
    args: dict
    leaked: bool = False

@dataclass
class NeedsApproval:
    name: str
    args: dict
@dataclass
class Final:
    text: str

@dataclass
class ModelTurn:
    text: str
    calls: int
    input_tokens: int
    output_tokens: int
    finish_reason: str

@dataclass
class ToolResult:
    name: str
    text: str
    status: Status = "ok"
    paths: list[str] = field(default_factory=list)