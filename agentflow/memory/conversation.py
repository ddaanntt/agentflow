"""Conversation history management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from pydantic import BaseModel, Field

from agentflow.core.message import Message


class Conversation(BaseModel):
    """A single conversation with messages."""

    id: str = Field(default_factory=lambda: str(uuid.uuid4()))
    title: str = ""
    messages: list[Message] = Field(default_factory=list)
    created_at: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    metadata: dict = Field(default_factory=dict)

    def add_message(self, message: Message) -> None:
        self.messages.append(message)

    def get_history(self, limit: int | None = None) -> list[Message]:
        if limit:
            return self.messages[-limit:]
        return self.messages


class ConversationManager:
    """Manages multiple conversations in memory."""

    def __init__(self) -> None:
        self._conversations: dict[str, Conversation] = {}

    def create(self, title: str = "", conversation_id: str | None = None) -> Conversation:
        """Create a new conversation."""
        conv = Conversation(id=conversation_id or str(uuid.uuid4()), title=title)
        self._conversations[conv.id] = conv
        return conv

    def get(self, conversation_id: str) -> Conversation | None:
        """Get a conversation by ID."""
        return self._conversations.get(conversation_id)

    def list_conversations(self) -> list[Conversation]:
        """List all conversations."""
        return list(self._conversations.values())

    def delete(self, conversation_id: str) -> bool:
        """Delete a conversation."""
        if conversation_id in self._conversations:
            del self._conversations[conversation_id]
            return True
        return False
