"""Web search tool using DuckDuckGo."""

from __future__ import annotations

from typing import Any

from agentflow.tools.base_tool import BaseTool, ToolParameter


class WebSearchTool(BaseTool):
    name = "web_search"
    description = "Search the web for information using DuckDuckGo. Returns top results with titles, URLs, and snippets."
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="The search query",
            required=True,
        ),
        ToolParameter(
            name="max_results",
            type="number",
            description="Maximum number of results to return (default: 5)",
            required=False,
        ),
    ]

    async def execute(self, query: str = "", max_results: int = 5, **kwargs: Any) -> str:
        if not query:
            return "Error: query is required"

        try:
            from duckduckgo_search import DDGS
        except ImportError:
            return "Error: duckduckgo-search package not installed"

        try:
            results = []
            with DDGS() as ddgs:
                for r in ddgs.text(query, max_results=max_results):
                    title = r.get("title", "")
                    href = r.get("href", "")
                    body = r.get("body", "")
                    results.append(f"**{title}**\nURL: {href}\n{body}")

            if not results:
                return "No results found."
            return "\n\n---\n\n".join(results)
        except Exception as e:
            return f"Search error: {e}"
