"""Shared context for agent collaboration."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class SharedContext(BaseModel):
    """Shared context passed between agents during a task execution."""

    task: str = ""
    plan: str = ""
    research_results: str = ""
    analysis_results: str = ""
    final_report: str = ""
    agent_outputs: dict[str, list[str]] = Field(default_factory=dict)
    metadata: dict[str, Any] = Field(default_factory=dict)

    def add_agent_output(self, agent_name: str, output: str) -> None:
        """Append output from a specific agent."""
        if agent_name not in self.agent_outputs:
            self.agent_outputs[agent_name] = []
        self.agent_outputs[agent_name].append(output)

    def get_context_for(self, agent_name: str) -> str:
        """Build a context string relevant to the given agent."""
        parts = []

        if self.task:
            parts.append(f"Original Task: {self.task}")
        if self.plan:
            parts.append(f"Execution Plan:\n{self.plan}")
        if self.research_results and agent_name in ("analyst", "writer"):
            parts.append(f"Research Findings:\n{self.research_results}")
        if self.analysis_results and agent_name == "writer":
            parts.append(f"Analysis Results:\n{self.analysis_results}")

        return "\n\n---\n\n".join(parts)

    def to_dict(self) -> dict[str, Any]:
        """Export context as dictionary."""
        return self.model_dump()
