"""Tests for the memory system."""

import pytest

from agentflow.memory.conversation import Conversation, ConversationManager
from agentflow.memory.context import SharedContext
from agentflow.core.message import Message


class TestConversation:
    def test_create(self):
        conv = Conversation()
        assert conv.id
        assert conv.messages == []

    def test_add_message(self):
        conv = Conversation()
        conv.add_message(Message.user("hello"))
        conv.add_message(Message.assistant("hi"))
        assert len(conv.messages) == 2

    def test_get_history(self):
        conv = Conversation()
        for i in range(5):
            conv.add_message(Message.user(f"msg {i}"))
        assert len(conv.get_history(limit=3)) == 3


class TestConversationManager:
    def test_create_and_get(self):
        mgr = ConversationManager()
        conv = mgr.create(title="test")
        assert mgr.get(conv.id) is not None

    def test_get_nonexistent(self):
        mgr = ConversationManager()
        assert mgr.get("nonexistent") is None

    def test_list(self):
        mgr = ConversationManager()
        mgr.create(title="a")
        mgr.create(title="b")
        assert len(mgr.list_conversations()) == 2

    def test_delete(self):
        mgr = ConversationManager()
        conv = mgr.create(title="test")
        assert mgr.delete(conv.id) is True
        assert mgr.get(conv.id) is None

    def test_delete_nonexistent(self):
        mgr = ConversationManager()
        assert mgr.delete("nonexistent") is False


class TestSharedContext:
    def test_add_agent_output(self):
        ctx = SharedContext(task="test")
        ctx.add_agent_output("researcher", "finding 1")
        ctx.add_agent_output("researcher", "finding 2")
        assert len(ctx.agent_outputs["researcher"]) == 2

    def test_get_context_for(self):
        ctx = SharedContext(task="test task")
        ctx.plan = "step 1"
        ctx.research_results = "data found"

        # Researcher should see task and plan, but not analysis
        researcher_ctx = ctx.get_context_for("researcher")
        assert "test task" in researcher_ctx
        assert "step 1" in researcher_ctx

        # Writer should see everything
        writer_ctx = ctx.get_context_for("writer")
        assert "data found" in writer_ctx

    def test_to_dict(self):
        ctx = SharedContext(task="test")
        d = ctx.to_dict()
        assert d["task"] == "test"
        assert isinstance(d, dict)
