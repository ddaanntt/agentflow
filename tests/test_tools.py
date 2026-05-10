"""Tests for the tool system."""

import pytest

from agentflow.tools.base_tool import BaseTool, ToolParameter
from agentflow.tools.registry import ToolRegistry


class MockTool(BaseTool):
    name = "mock_tool"
    description = "A mock tool for testing"
    parameters = [
        ToolParameter(name="input", type="string", description="Input value"),
    ]

    async def execute(self, input: str = "", **kwargs) -> str:
        return f"processed: {input}"


class ErrorTool(BaseTool):
    name = "error_tool"
    description = "A tool that always errors"
    parameters = []

    async def execute(self, **kwargs) -> str:
        raise ValueError("intentional error")


@pytest.fixture
def registry():
    reg = ToolRegistry()
    reg.register(MockTool())
    reg.register(ErrorTool())
    return reg


class TestToolRegistry:
    def test_register_and_get(self, registry):
        tool = registry.get("mock_tool")
        assert tool is not None
        assert tool.name == "mock_tool"

    def test_get_nonexistent(self, registry):
        assert registry.get("nonexistent") is None

    def test_list_tools(self, registry):
        names = registry.list_tools()
        assert "mock_tool" in names
        assert "error_tool" in names

    def test_contains(self, registry):
        assert "mock_tool" in registry
        assert "nonexistent" not in registry

    def test_get_schemas(self, registry):
        schemas = registry.get_schemas(["mock_tool"])
        assert len(schemas) == 1
        assert schemas[0]["function"]["name"] == "mock_tool"
        assert "input" in schemas[0]["function"]["parameters"]["properties"]

    def test_get_schemas_all(self, registry):
        schemas = registry.get_schemas()
        assert len(schemas) == 2

    @pytest.mark.asyncio
    async def test_execute(self, registry):
        result = await registry.execute("mock_tool", {"input": "hello"})
        assert result == "processed: hello"

    @pytest.mark.asyncio
    async def test_execute_not_found(self, registry):
        result = await registry.execute("nonexistent", {})
        assert "not found" in result

    @pytest.mark.asyncio
    async def test_execute_error(self, registry):
        result = await registry.execute("error_tool", {})
        assert "Error" in result


class TestBaseToolSchema:
    def test_schema_generation(self):
        tool = MockTool()
        schema = tool.to_openai_schema()
        assert schema["type"] == "function"
        assert schema["function"]["name"] == "mock_tool"
        assert "input" in schema["function"]["parameters"]["properties"]
        assert "input" in schema["function"]["parameters"]["required"]
