"""API routes."""

from __future__ import annotations

import json
import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

from agentflow.api.models import HealthResponse, TaskRequest, TaskResponse
from agentflow.core.llm_client import LLMClient
from agentflow.memory.storage import Storage
from agentflow.orchestrator import Orchestrator

logger = logging.getLogger(__name__)

# Global instances
orchestrator: Orchestrator | None = None
storage: Storage | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Initialize and cleanup resources."""
    global orchestrator, storage

    # Initialize storage
    db_path = os.getenv("DATABASE_PATH", "data/agentflow.db")
    storage = Storage(db_path)
    await storage.initialize()

    # Initialize LLM client
    api_key = os.getenv("OPENAI_API_KEY", "")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL", "gpt-4o")

    llm = LLMClient(api_key=api_key, base_url=base_url, model=model)
    orchestrator = Orchestrator(llm_client=llm, storage=storage)

    logger.info("AgentFlow API started")
    yield

    # Cleanup
    if storage:
        await storage.close()
    logger.info("AgentFlow API stopped")


app = FastAPI(
    title="AgentFlow API",
    description="Multi-Agent Research & Analysis System",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health", response_model=HealthResponse)
async def health_check():
    return HealthResponse()


@app.post("/api/task", response_model=TaskResponse)
async def execute_task(request: TaskRequest):
    """Execute a task through the agent pipeline."""
    if not orchestrator:
        return {"error": "Orchestrator not initialized"}

    result = await orchestrator.execute(request.task)
    return TaskResponse(
        conversation_id=result["conversation_id"],
        plan=result["plan"],
        research=result["research"],
        analysis=result["analysis"],
        report=result["report"],
    )


@app.websocket("/ws/task")
async def websocket_task(websocket: WebSocket):
    """WebSocket endpoint for streaming task execution."""
    await websocket.accept()

    if not orchestrator:
        await websocket.send_json({"type": "error", "message": "Orchestrator not initialized"})
        await websocket.close()
        return

    try:
        while True:
            data = await websocket.receive_text()
            request = json.loads(data)
            task = request.get("task", "")

            if not task:
                await websocket.send_json({"type": "error", "message": "No task provided"})
                continue

            async for event in orchestrator.execute_stream(task):
                await websocket.send_json(event)

    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        try:
            await websocket.send_json({"type": "error", "message": str(e)})
        except Exception:
            pass
