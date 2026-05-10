"""Tests for the orchestrator."""

import pytest
from unittest.mock import AsyncMock, MagicMock, patch

from agentflow.core.message import Message
from agentflow.orchestrator import Orchestrator, create_default_registry


class TestToolRegistry:
    def test_create_default_registry(self):
        registry = create_default_registry()
        tools = registry.list_tools()
        assert "web_search" in tools
        assert "calculator" in tools
        assert "code_executor" in tools
        assert "file_reader" in tools
        assert "wikipedia" in tools
        assert len(tools) == 5


@pytest.fixture
def mock_llm():
    llm = AsyncMock()
    return llm


@pytest.fixture
def orchestrator(mock_llm):
    return Orchestrator(llm_client=mock_llm)


class TestOrchestrator:
    @pytest.mark.asyncio
    async def test_execute_pipeline(self, orchestrator, mock_llm):
        """Test that orchestrator calls all agents in sequence."""
        # Mock each agent's LLM call to return a simple answer
        mock_llm.chat.return_value = Message.assistant("Test result")

        result = await orchestrator.execute("Test task")

        assert "conversation_id" in result
        assert "plan" in result
        assert "research" in result
        assert "analysis" in result
        assert "report" in result
        assert "log" in result

    @pytest.mark.asyncio
    async def test_agents_initialized(self, orchestrator):
        assert orchestrator.planner.name == "planner"
        assert orchestrator.researcher.name == "researcher"
        assert orchestrator.analyst.name == "analyst"
        assert orchestrator.writer.name == "writer"
