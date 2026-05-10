"""Streamlit frontend for AgentFlow."""

from __future__ import annotations

import asyncio
import json
import os

import streamlit as st
from dotenv import load_dotenv

from agentflow.core.llm_client import LLMClient
from agentflow.memory.storage import Storage
from agentflow.orchestrator import Orchestrator

load_dotenv()

st.set_page_config(
    page_title="AgentFlow",
    page_icon="🤖",
    layout="wide",
)

st.title("🤖 AgentFlow")
st.caption("Multi-Agent Research & Analysis System")


@st.cache_resource
def get_orchestrator():
    """Initialize the orchestrator (cached)."""
    api_key = os.getenv("OPENAI_API_KEY", "")
    base_url = os.getenv("OPENAI_BASE_URL", "https://api.openai.com/v1")
    model = os.getenv("OPENAI_MODEL", "gpt-4o")
    llm = LLMClient(api_key=api_key, base_url=base_url, model=model)
    return Orchestrator(llm_client=llm)


orchestrator = get_orchestrator()

# Sidebar: task input
with st.sidebar:
    st.header("Task Input")
    task = st.text_area(
        "Enter your research task:",
        placeholder="e.g., Compare the top 3 Python web frameworks in 2024...",
        height=150,
    )
    execute_btn = st.button("🚀 Execute", type="primary", use_container_width=True)

    st.divider()
    st.header("Example Tasks")
    examples = [
        "Compare Python async frameworks: FastAPI vs Django vs Flask",
        "Analyze the pros and cons of microservices vs monolithic architecture",
        "Research the current state of AI code generation tools",
        "Evaluate different database options for a real-time chat application",
    ]
    for example in examples:
        if st.button(example, use_container_width=True):
            task = example
            execute_btn = True

# Main area: results
if execute_btn and task:
    st.header("Execution Progress")

    # Phase indicators
    phases = ["Planning", "Research", "Analysis", "Writing"]
    phase_containers = {p: st.expander(f"📋 {p}", expanded=False) for p in phases}
    report_container = st.container()

    async def run_task():
        results = {}
        async for event in orchestrator.execute_stream(task):
            etype = event.get("type", "")

            if etype == "phase":
                phase = event.get("phase", "")
                phase_map = {
                    "planning": "Planning",
                    "research": "Research",
                    "analysis": "Analysis",
                    "writing": "Writing",
                }
                current = phase_map.get(phase, phase)
                if current in phase_containers:
                    phase_containers[current].markdown(f"**{current}** in progress...")

            elif etype == "content":
                agent = event.get("agent", "")
                text = event.get("text", "")
                phase_map = {
                    "planner": "Planning",
                    "researcher": "Research",
                    "analyst": "Analysis",
                    "writer": "Writing",
                }
                phase = phase_map.get(agent, "")
                if phase in phase_containers:
                    phase_containers[phase].markdown(text)

            elif etype == "tool_call":
                tool = event.get("tool", "")
                args = event.get("args", {})
                agent = event.get("agent", "")
                phase_map = {
                    "planner": "Planning",
                    "researcher": "Research",
                    "analyst": "Analysis",
                    "writer": "Writing",
                }
                phase = phase_map.get(agent, "")
                if phase in phase_containers:
                    phase_containers[phase].code(
                        f"🔧 Calling: {tool}({json.dumps(args, ensure_ascii=False)[:200]})"
                    )

            elif etype == "done":
                agent = event.get("agent", "")
                answer = event.get("answer", "")
                results[agent] = answer

        return results

    results = asyncio.run(run_task())

    # Show final report
    with report_container:
        st.header("📊 Final Report")
        report_text = results.get("writer", "No report generated")
        st.markdown(report_text)

elif not task:
    st.info("👈 Enter a task in the sidebar or select an example to get started.")
