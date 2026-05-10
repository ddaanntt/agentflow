"""Tests for the base agent."""

import pytest
from unittest.mock import AsyncMock, MagicMock

from agentflow.core.base_agent import BaseAgent
from agentflow.core.message import Message, MessageRole, ToolCall, ToolResult
from agentflow.tools.base_tool import BaseTool, ToolParameter
from agentflow.tools.registry import ToolRegistry


class DummyTool(BaseTool):
    name = "dummy"
    description = "Returns the input"
    parameters = [ToolParameter(name="text", type="string", description="Input text")]

    async def execute(self, text: str = "", **kwargs) -> str:
        return f"echo: {text}"


class DummyAgent(BaseAgent):
    name = "dummy"
    system_prompt = "You are a test agent. Task: $task"
    tool_names = ["dummy"]


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    return llm


@pytest.fixture
def tool_registry():
    reg = ToolRegistry()
    reg.register(DummyTool())
    return reg


@pytest.fixture
def agent(mock_llm, tool_registry):
    return DummyAgent(llm_client=mock_llm, tool_registry=tool_registry)


class TestBaseAgent:
    def test_system_message(self, agent):
        msg = agent.get_system_message(task="test task")
        assert msg.role == MessageRole.SYSTEM
        assert "test task" in msg.content

    def test_tool_schemas(self, agent):
        schemas = agent.get_tool_schemas()
        assert len(schemas) == 1
        assert schemas[0]["function"]["name"] == "dummy"

    @pytest.mark.asyncio
    async def test_run_direct_answer(self, agent, mock_llm):
        """Agent returns answer directly without tool calls."""
        mock_llm.chat.return_value = Message.assistant("The answer is 42.")

        answer, log = await agent.run(task="What is the answer?")

        assert answer == "The answer is 42."
        assert len(log) == 1
        assert log[0]["action"] == "final_answer"

    @pytest.mark.asyncio
    async def test_run_with_tool_call(self, agent, mock_llm):
        """Agent calls a tool then returns answer."""
        # First call: tool call, second call: final answer
        tool_call = ToolCall(id="tc_1", name="dummy", arguments={"text": "hello"})
        mock_llm.chat.side_effect = [
            Message.assistant(tool_calls=[tool_call]),
            Message.assistant("Done: echo: hello"),
        ]

        answer, log = await agent.run(task="Say hello")

        assert "Done" in answer
        assert len(log) == 2
        assert log[0]["tool_calls"][0]["tool"] == "dummy"
