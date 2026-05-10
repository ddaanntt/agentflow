"""API request/response models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class TaskRequest(BaseModel):
    """Request to execute a task."""

    task: str = Field(..., min_length=1, description="The task to execute")
    conversation_id: str | None = Field(None, description="Optional conversation ID to continue")


class TaskResponse(BaseModel):
    """Response from task execution."""

    conversation_id: str
    plan: str
    research: str
    analysis: str
    report: str


class ConversationSummary(BaseModel):
    """Summary of a conversation."""

    id: str
    title: str
    created_at: str


class HealthResponse(BaseModel):
    """Health check response."""

    status: str = "ok"
    version: str = "0.1.0"
