# AgentFlow

Multi-Agent Research & Analysis System — a lightweight, self-built agent framework demonstrating multi-agent collaboration, tool use, and memory management.

## Architecture

```
┌─────────────────────────────────────────────┐
│                  User Interface              │
│              (Streamlit / API)               │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│              Orchestrator                    │
│         (task dispatch + flow control)       │
└──┬──────────┬──────────┬──────────┬─────────┘
   │          │          │          │
┌──▼──┐  ┌───▼───┐  ┌───▼───┐  ┌───▼───┐
│Plan │  │Search │  │Analyst│  │Writer │
│Agent│  │ Agent │  │ Agent │  │ Agent │
└──┬──┘  └───┬───┘  └───┬───┘  └───┬───┘
   │         │          │          │
┌──▼─────────▼──────────▼──────────▼─────────┐
│              Tool Registry                   │
│  (web_search / file_read / code_exec / ...)  │
└─────────────────┬───────────────────────────┘
                  │
┌─────────────────▼───────────────────────────┐
│           Memory & State Manager             │
│      (conversation / context / SQLite)       │
└─────────────────────────────────────────────┘
```

## Features

- **Multi-Agent Collaboration**: 4 specialized agents (Planner, Researcher, Analyst, Writer) work together through an orchestrated pipeline
- **ReAct Pattern**: Each agent uses the Think → Act → Observe loop for reasoning and tool use
- **Plugin Tool System**: Extensible tool registry with 5 built-in tools (web search, file reader, code executor, calculator, Wikipedia)
- **Memory Management**: Conversation history with SQLite persistence and shared context between agents
- **Streaming Output**: Real-time streaming via WebSocket
- **Self-Built Framework**: No LangChain dependency — demonstrates core AI engineering patterns

## Tech Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python + FastAPI |
| LLM | OpenAI API (compatible with any OpenAI-format API) |
| Agent Framework | Custom ReAct implementation |
| Tool System | Plugin-based registry |
| Frontend | Streamlit |
| Storage | SQLite + aiosqlite |
| Testing | pytest + pytest-asyncio |

## Quick Start

### 1. Install dependencies

```bash
pip install -e ".[dev]"
```

### 2. Configure environment

```bash
cp .env.example .env
# Edit .env with your API key
```

### 3. Run the API server

```bash
python -m agentflow.api.server
```

### 4. Run the Streamlit UI

```bash
streamlit run agentflow/ui/app.py
```

### 5. Run tests

```bash
pytest
```

## Project Structure

```
agentflow/
├── agentflow/
│   ├── core/           # Agent framework: base agent, LLM client, messages, prompts
│   ├── tools/          # Tool system: base tool, registry, 5 built-in tools
│   ├── agents/         # Specialized agents: planner, researcher, analyst, writer
│   ├── memory/         # Memory system: conversation, context, SQLite storage
│   ├── api/            # FastAPI server with WebSocket support
│   ├── ui/             # Streamlit frontend
│   └── orchestrator.py # Multi-agent orchestration engine
├── tests/              # Unit tests
├── examples/           # Example tasks
├── pyproject.toml      # Project config and dependencies
├── Dockerfile          # Container image
└── docker-compose.yml  # One-command deployment
```

## API Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/health` | Health check |
| POST | `/api/task` | Execute a task (returns full result) |
| WS | `/ws/task` | Execute a task (streaming via WebSocket) |

## Example Usage

```python
from agentflow.core.llm_client import LLMClient
from agentflow.orchestrator import Orchestrator

llm = LLMClient(api_key="your-key", model="gpt-4o")
orchestrator = Orchestrator(llm_client=llm)

result = await orchestrator.execute(
    "Compare the top 3 Python web frameworks in 2024"
)
print(result["report"])
```

## License

MIT
