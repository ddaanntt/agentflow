"""Persistent storage using SQLite."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from pathlib import Path

import aiosqlite

from agentflow.core.message import Message

logger = logging.getLogger(__name__)

CREATE_TABLES_SQL = """
CREATE TABLE IF NOT EXISTS conversations (
    id TEXT PRIMARY KEY,
    title TEXT NOT NULL DEFAULT '',
    created_at TEXT NOT NULL,
    metadata TEXT DEFAULT '{}'
);

CREATE TABLE IF NOT EXISTS messages (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    conversation_id TEXT NOT NULL,
    role TEXT NOT NULL,
    content TEXT DEFAULT '',
    tool_calls TEXT DEFAULT '[]',
    tool_result TEXT,
    name TEXT,
    metadata TEXT DEFAULT '{}',
    created_at TEXT NOT NULL,
    FOREIGN KEY (conversation_id) REFERENCES conversations(id)
);
"""


class Storage:
    """Async SQLite storage for conversations and messages."""

    def __init__(self, db_path: str = "data/agentflow.db"):
        self.db_path = db_path
        self._db: aiosqlite.Connection | None = None

    async def initialize(self) -> None:
        """Create database and tables if they don't exist."""
        Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._db = await aiosqlite.connect(self.db_path)
        await self._db.executescript(CREATE_TABLES_SQL)
        await self._db.commit()
        logger.info(f"Storage initialized at {self.db_path}")

    async def close(self) -> None:
        """Close the database connection."""
        if self._db:
            await self._db.close()
            self._db = None

    async def create_conversation(self, conversation_id: str, title: str = "") -> None:
        """Create a new conversation record."""
        now = datetime.now(timezone.utc).isoformat()
        await self._db.execute(
            "INSERT INTO conversations (id, title, created_at) VALUES (?, ?, ?)",
            (conversation_id, title, now),
        )
        await self._db.commit()

    async def save_message(self, conversation_id: str, message: Message) -> None:
        """Save a message to a conversation."""
        now = datetime.now(timezone.utc).isoformat()
        tool_calls_json = json.dumps(
            [tc.model_dump() for tc in message.tool_calls], ensure_ascii=False
        )
        tool_result_json = (
            json.dumps(message.tool_result.model_dump(), ensure_ascii=False)
            if message.tool_result
            else None
        )
        await self._db.execute(
            """INSERT INTO messages
            (conversation_id, role, content, tool_calls, tool_result, name, metadata, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
            (
                conversation_id,
                message.role.value,
                message.content,
                tool_calls_json,
                tool_result_json,
                message.name,
                json.dumps(message.metadata, ensure_ascii=False),
                now,
            ),
        )
        await self._db.commit()

    async def get_messages(self, conversation_id: str, limit: int = 100) -> list[Message]:
        """Retrieve messages for a conversation."""
        cursor = await self._db.execute(
            "SELECT role, content, tool_calls, tool_result, name, metadata FROM messages "
            "WHERE conversation_id = ? ORDER BY id ASC LIMIT ?",
            (conversation_id, limit),
        )
        rows = await cursor.fetchall()
        messages = []
        for row in rows:
            role, content, tool_calls_json, tool_result_json, name, metadata_json = row
            msg = Message(
                role=role,
                content=content or "",
                name=name,
            )
            messages.append(msg)
        return messages

    async def list_conversations(self) -> list[dict]:
        """List all conversations with metadata."""
        cursor = await self._db.execute(
            "SELECT id, title, created_at FROM conversations ORDER BY created_at DESC"
        )
        rows = await cursor.fetchall()
        return [{"id": r[0], "title": r[1], "created_at": r[2]} for r in rows]

    async def delete_conversation(self, conversation_id: str) -> None:
        """Delete a conversation and its messages."""
        await self._db.execute(
            "DELETE FROM messages WHERE conversation_id = ?", (conversation_id,)
        )
        await self._db.execute("DELETE FROM conversations WHERE id = ?", (conversation_id,))
        await self._db.commit()
