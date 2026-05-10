"""Base agent with ReAct (Reasoning + Acting) loop."""

from __future__ import annotations

import logging
import uuid
from abc import ABC
from typing import Any, AsyncIterator

from agentflow.core.llm_client import LLMClient
from agentflow.core.message import Message, MessageRole, ToolCall, ToolResult
from agentflow.core.prompt import PromptTemplate
from agentflow.tools.registry import ToolRegistry

logger = logging.getLogger(__name__)

# Maximum iterations to prevent infinite loops
MAX_ITERATIONS = 10


class BaseAgent(ABC):
    """Base class for all agents implementing the ReAct pattern.

    Subclasses should set:
        - name: agent identifier
        - system_prompt: system prompt template (can use $variable syntax)
        - tool_names: list of tool names this agent can use
    """

    name: str = "base_agent"
    system_prompt: str = "You are a helpful assistant."
    tool_names: list[str] = []

    def __init__(self, llm_client: LLMClient, tool_registry: ToolRegistry):
        self.llm = llm_client
        self.tools = tool_registry
        self._conversation_id: str = ""

    def set_conversation_id(self, conversation_id: str) -> None:
        self._conversation_id = conversation_id

    def get_system_message(self, **kwargs: Any) -> Message:
        """Build the system message, optionally rendering a template."""
        try:
            tmpl = PromptTemplate(self.system_prompt)
            content = tmpl.render(**kwargs)
        except (ValueError, KeyError):
            content = self.system_prompt
        return Message.system(content)

    def get_tool_schemas(self) -> list[dict[str, Any]]:
        """Get OpenAI tool schemas for this agent's tools."""
        if not self.tool_names:
            return []
        return self.tools.get_schemas(self.tool_names)

    async def run(
        self,
        task: str,
        context: str = "",
        max_iterations: int = MAX_ITERATIONS,
    ) -> tuple[str, list[dict[str, Any]]]:
        """Execute the ReAct loop: think → act → observe → repeat.

        Returns:
            (final_answer, execution_log) where execution_log records each step.
        """
        messages: list[Message] = []
        log: list[dict[str, Any]] = []

        # Build system message
        system_msg = self.get_system_message(task=task, context=context)
        messages.append(system_msg)

        # Add user task
        user_content = task
        if context:
            user_content = f"Context:\n{context}\n\nTask:\n{task}"
        messages.append(Message.user(user_content))

        tool_schemas = self.get_tool_schemas()

        for iteration in range(max_iterations):
            logger.info(f"[{self.name}] Iteration {iteration + 1}/{max_iterations}")

            # Call LLM
            response = await self.llm.chat(messages=messages, tools=tool_schemas or None)
            messages.append(response)

            # Log the response
            step: dict[str, Any] = {
                "iteration": iteration + 1,
                "agent": self.name,
                "content": response.content,
            }

            # If no tool calls, we have the final answer
            if not response.tool_calls:
                step["action"] = "final_answer"
                log.append(step)
                return response.content, log

            # Execute tool calls
            step["tool_calls"] = []
            for tc in response.tool_calls:
                logger.info(f"[{self.name}] Calling tool: {tc.name}({tc.arguments})")
                result_content = await self.tools.execute(tc.name, tc.arguments)

                tool_result = ToolResult(
                    tool_call_id=tc.id,
                    name=tc.name,
                    content=result_content,
                    is_error=result_content.startswith("Error"),
                )
                messages.append(Message.tool(tool_result))

                step["tool_calls"].append({
                    "tool": tc.name,
                    "arguments": tc.arguments,
                    "result": result_content[:500],  # Truncate for log
                })

            log.append(step)

        # Max iterations reached
        logger.warning(f"[{self.name}] Max iterations ({max_iterations}) reached")
        return "I was unable to complete the task within the iteration limit.", log

    async def run_stream(
        self,
        task: str,
        context: str = "",
        max_iterations: int = MAX_ITERATIONS,
    ) -> AsyncIterator[dict[str, Any]]:
        """Stream the ReAct loop, yielding events at each step."""
        yield {"type": "start", "agent": self.name, "task": task}

        messages: list[Message] = []
        system_msg = self.get_system_message(task=task, context=context)
        messages.append(system_msg)

        user_content = task
        if context:
            user_content = f"Context:\n{context}\n\nTask:\n{task}"
        messages.append(Message.user(user_content))

        tool_schemas = self.get_tool_schemas()

        for iteration in range(max_iterations):
            yield {"type": "thinking", "agent": self.name, "iteration": iteration + 1}

            response = await self.llm.chat(messages=messages, tools=tool_schemas or None)
            messages.append(response)

            if response.content:
                yield {"type": "content", "agent": self.name, "text": response.content}

            if not response.tool_calls:
                yield {"type": "done", "agent": self.name, "answer": response.content}
                return

            for tc in response.tool_calls:
                yield {"type": "tool_call", "agent": self.name, "tool": tc.name, "args": tc.arguments}

                result_content = await self.tools.execute(tc.name, tc.arguments)

                tool_result = ToolResult(
                    tool_call_id=tc.id,
                    name=tc.name,
                    content=result_content,
                    is_error=result_content.startswith("Error"),
                )
                messages.append(Message.tool(tool_result))

                yield {
                    "type": "tool_result",
                    "agent": self.name,
                    "tool": tc.name,
                    "result": result_content[:500],
                }

        yield {"type": "error", "agent": self.name, "message": "Max iterations reached"}
