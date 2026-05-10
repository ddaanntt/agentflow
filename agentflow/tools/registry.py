"""Tool registry for discovering and managing tools."""

from __future__ import annotations

from typing import Any

from agentflow.tools.base_tool import BaseTool


class ToolRegistry:
    """Registry that manages available tools."""

    def __init__(self) -> None:
        self._tools: dict[str, BaseTool] = {}

    def register(self, tool: BaseTool) -> None:
        """Register a tool."""
        if not tool.name:
            raise ValueError("Tool must have a name")
        self._tools[tool.name] = tool

    def get(self, name: str) -> BaseTool | None:
        """Get a tool by name."""
        return self._tools.get(name)

    def list_tools(self) -> list[str]:
        """List all registered tool names."""
        return list(self._tools.keys())

    def get_schemas(self, names: list[str] | None = None) -> list[dict[str, Any]]:
        """Get OpenAI-compatible schemas for specified tools (or all)."""
        target = names or list(self._tools.keys())
        schemas = []
        for name in target:
            tool = self._tools.get(name)
            if tool:
                schemas.append(tool.to_openai_schema())
        return schemas

    async def execute(self, name: str, arguments: dict[str, Any]) -> str:
        """Execute a tool by name with given arguments."""
        tool = self._tools.get(name)
        if not tool:
            return f"Error: tool '{name}' not found"
        try:
            return await tool.execute(**arguments)
        except Exception as e:
            return f"Error executing tool '{name}': {e}"

    def __contains__(self, name: str) -> bool:
        return name in self._tools
