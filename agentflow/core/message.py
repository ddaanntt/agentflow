"""Message types for agent communication."""

from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class MessageRole(str, Enum):
    SYSTEM = "system"
    USER = "user"
    ASSISTANT = "assistant"
    TOOL = "tool"


class ToolCall(BaseModel):
    """A tool call requested by the assistant."""

    id: str
    name: str
    arguments: dict[str, Any]


class ToolResult(BaseModel):
    """Result returned by a tool execution."""

    tool_call_id: str
    name: str
    content: str
    is_error: bool = False


class Message(BaseModel):
    """A single message in a conversation."""

    role: MessageRole
    content: str = ""
    tool_calls: list[ToolCall] = Field(default_factory=list)
    tool_result: ToolResult | None = None
    name: str | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)

    @classmethod
    def system(cls, content: str) -> Message:
        return cls(role=MessageRole.SYSTEM, content=content)

    @classmethod
    def user(cls, content: str) -> Message:
        return cls(role=MessageRole.USER, content=content)

    @classmethod
    def assistant(cls, content: str = "", tool_calls: list[ToolCall] | None = None) -> Message:
        return cls(role=MessageRole.ASSISTANT, content=content, tool_calls=tool_calls or [])

    @classmethod
    def tool(cls, tool_result: ToolResult) -> Message:
        return cls(
            role=MessageRole.TOOL,
            content=tool_result.content,
            tool_result=tool_result,
            name=tool_result.name,
        )

    def to_openai_dict(self) -> dict[str, Any]:
        """Convert to OpenAI API message format."""
        base: dict[str, Any] = {"role": self.role.value}

        if self.role == MessageRole.TOOL and self.tool_result:
            base["content"] = self.content
            base["tool_call_id"] = self.tool_result.tool_call_id
            return base

        if self.tool_calls:
            base["content"] = self.content or None
            base["tool_calls"] = [
                {
                    "id": tc.id,
                    "type": "function",
                    "function": {"name": tc.name, "arguments": _serialize_args(tc.arguments)},
                }
                for tc in self.tool_calls
            ]
        else:
            base["content"] = self.content

        return base


def _serialize_args(args: dict[str, Any]) -> str:
    """Serialize tool arguments to JSON string."""
    import json

    return json.dumps(args, ensure_ascii=False)
