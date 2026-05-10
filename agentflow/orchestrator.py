"""Orchestrator: coordinates multiple agents to complete a task."""

from __future__ import annotations

import logging
import uuid
from typing import Any, AsyncIterator

from agentflow.agents.analyst import AnalystAgent
from agentflow.agents.planner import PlannerAgent
from agentflow.agents.researcher import ResearcherAgent
from agentflow.agents.writer import WriterAgent
from agentflow.core.llm_client import LLMClient
from agentflow.memory.context import SharedContext
from agentflow.memory.conversation import ConversationManager
from agentflow.memory.storage import Storage
from agentflow.tools.registry import ToolRegistry
from agentflow.tools.calculator import CalculatorTool
from agentflow.tools.code_executor import CodeExecutorTool
from agentflow.tools.file_reader import FileReaderTool
from agentflow.tools.web_search import WebSearchTool
from agentflow.tools.wikipedia import WikipediaTool

logger = logging.getLogger(__name__)


def create_default_registry() -> ToolRegistry:
    """Create a tool registry with all built-in tools."""
    registry = ToolRegistry()
    registry.register(WebSearchTool())
    registry.register(FileReaderTool())
    registry.register(CodeExecutorTool())
    registry.register(CalculatorTool())
    registry.register(WikipediaTool())
    return registry


class Orchestrator:
    """Coordinates multiple agents to complete a complex task.

    Flow:
    1. Planner decomposes the task into steps
    2. Researcher gathers information
    3. Analyst processes and analyzes data
    4. Writer produces the final report
    """

    def __init__(
        self,
        llm_client: LLMClient,
        tool_registry: ToolRegistry | None = None,
        storage: Storage | None = None,
    ):
        self.llm = llm_client
        self.tools = tool_registry or create_default_registry()
        self.storage = storage
        self.conversations = ConversationManager()

        # Initialize agents
        self.planner = PlannerAgent(self.llm, self.tools)
        self.researcher = ResearcherAgent(self.llm, self.tools)
        self.analyst = AnalystAgent(self.llm, self.tools)
        self.writer = WriterAgent(self.llm, self.tools)

    async def execute(self, task: str) -> dict[str, Any]:
        """Execute a task through the full agent pipeline.

        Returns a dict with:
            - conversation_id: ID of the conversation
            - plan: the execution plan
            - research: research findings
            - analysis: analysis results
            - report: final report
            - log: execution log from all agents
        """
        conversation_id = str(uuid.uuid4())
        context = SharedContext(task=task)
        all_log: list[dict[str, Any]] = []

        # Initialize storage if available
        if self.storage:
            await self.storage.create_conversation(conversation_id, title=task[:100])

        # Step 1: Planning
        logger.info("=== Step 1: Planning ===")
        plan, plan_log = await self.planner.run(task=task)
        context.plan = plan
        context.add_agent_output("planner", plan)
        all_log.extend(plan_log)

        # Step 2: Research
        logger.info("=== Step 2: Research ===")
        research_task = f"Based on the following plan, gather the needed information.\n\nPlan:\n{plan}"
        research, research_log = await self.researcher.run(
            task=research_task,
            context=context.get_context_for("researcher"),
        )
        context.research_results = research
        context.add_agent_output("researcher", research)
        all_log.extend(research_log)

        # Step 3: Analysis
        logger.info("=== Step 3: Analysis ===")
        analysis_task = f"Analyze the research findings and extract key insights.\n\nResearch:\n{research}"
        analysis, analysis_log = await self.analyst.run(
            task=analysis_task,
            context=context.get_context_for("analyst"),
        )
        context.analysis_results = analysis
        context.add_agent_output("analyst", analysis)
        all_log.extend(analysis_log)

        # Step 4: Writing
        logger.info("=== Step 4: Writing ===")
        writer_task = "Synthesize all the gathered information and analysis into a comprehensive report."
        report, writer_log = await self.writer.run(
            task=writer_task,
            context=context.get_context_for("writer"),
        )
        context.final_report = report
        context.add_agent_output("writer", report)
        all_log.extend(writer_log)

        # Save to storage if available
        if self.storage:
            from agentflow.core.message import Message
            await self.storage.save_message(conversation_id, Message.user(task))
            await self.storage.save_message(conversation_id, Message.assistant(report))

        return {
            "conversation_id": conversation_id,
            "plan": plan,
            "research": research,
            "analysis": analysis,
            "report": report,
            "log": all_log,
        }

    async def execute_stream(self, task: str) -> AsyncIterator[dict[str, Any]]:
        """Stream the execution, yielding events from all agents."""
        conversation_id = str(uuid.uuid4())
        context = SharedContext(task=task)

        yield {"type": "start", "conversation_id": conversation_id, "task": task}

        # Step 1: Planning
        yield {"type": "phase", "phase": "planning"}
        async for event in self.planner.run_stream(task=task):
            yield event
        # Get the plan from the last content event
        plan = ""
        messages = [self.planner.get_system_message(task=task)]
        from agentflow.core.message import Message
        messages.append(Message.user(task))
        response = await self.planner.llm.chat(messages=messages)
        plan = response.content
        context.plan = plan
        yield {"type": "plan_complete", "plan": plan}

        # Step 2: Research
        yield {"type": "phase", "phase": "research"}
        research_task = f"Based on the following plan, gather the needed information.\n\nPlan:\n{plan}"
        async for event in self.researcher.run_stream(
            task=research_task,
            context=context.get_context_for("researcher"),
        ):
            yield event
        context.research_results = "Research completed"
        yield {"type": "phase_complete", "phase": "research"}

        # Step 3: Analysis
        yield {"type": "phase", "phase": "analysis"}
        async for event in self.analyst.run_stream(
            task="Analyze the research findings and extract key insights.",
            context=context.get_context_for("analyst"),
        ):
            yield event
        yield {"type": "phase_complete", "phase": "analysis"}

        # Step 4: Writing
        yield {"type": "phase", "phase": "writing"}
        async for event in self.writer.run_stream(
            task="Synthesize all the gathered information and analysis into a comprehensive report.",
            context=context.get_context_for("writer"),
        ):
            yield event
        yield {"type": "phase_complete", "phase": "writing"}

        yield {"type": "complete", "conversation_id": conversation_id}
