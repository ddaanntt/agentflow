"""Wikipedia lookup tool."""

from __future__ import annotations

from typing import Any

from agentflow.tools.base_tool import BaseTool, ToolParameter


class WikipediaTool(BaseTool):
    name = "wikipedia"
    description = "Search Wikipedia and retrieve article summaries. Use for factual information about well-known topics."
    parameters = [
        ToolParameter(
            name="query",
            type="string",
            description="Search query or article title",
            required=True,
        ),
        ToolParameter(
            name="sentences",
            type="number",
            description="Number of sentences in the summary (default: 3)",
            required=False,
        ),
    ]

    async def execute(self, query: str = "", sentences: int = 3, **kwargs: Any) -> str:
        if not query:
            return "Error: query is required"

        try:
            import wikipedia
        except ImportError:
            return "Error: wikipedia package not installed"

        try:
            summary = wikipedia.summary(query, sentences=sentences)
            page = wikipedia.page(query)
            return f"**{page.title}**\nURL: {page.url}\n\n{summary}"
        except wikipedia.DisambiguationError as e:
            options = e.options[:5]
            return f"Ambiguous query. Did you mean: {', '.join(options)}?"
        except wikipedia.PageError:
            return f"No Wikipedia article found for '{query}'"
        except Exception as e:
            return f"Wikipedia error: {e}"
