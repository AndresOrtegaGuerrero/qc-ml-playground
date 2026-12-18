from dataclasses import dataclass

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
class ToolResult:
    name: str
    text: str

@dataclass
class Final:
    text: str