"""File reader tool for reading local files."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from agentflow.tools.base_tool import BaseTool, ToolParameter


class FileReaderTool(BaseTool):
    name = "file_reader"
    description = "Read the contents of a local text file. Supports common text formats (txt, md, py, json, csv, etc.)."
    parameters = [
        ToolParameter(
            name="path",
            type="string",
            description="Path to the file to read",
            required=True,
        ),
        ToolParameter(
            name="max_lines",
            type="number",
            description="Maximum number of lines to read (default: 500)",
            required=False,
        ),
    ]

    ALLOWED_EXTENSIONS = {
        ".txt", ".md", ".py", ".json", ".csv", ".yaml", ".yml",
        ".toml", ".ini", ".cfg", ".conf", ".log", ".xml", ".html",
        ".css", ".js", ".ts", ".sh", ".bash", ".env.example",
    }

    async def execute(self, path: str = "", max_lines: int = 500, **kwargs: Any) -> str:
        if not path:
            return "Error: path is required"

        file_path = Path(path)

        if not file_path.exists():
            return f"Error: file '{path}' does not exist"

        if not file_path.is_file():
            return f"Error: '{path}' is not a file"

        ext = file_path.suffix.lower()
        if ext not in self.ALLOWED_EXTENSIONS:
            return f"Error: file type '{ext}' is not allowed for reading"

        try:
            with open(file_path, encoding="utf-8", errors="replace") as f:
                lines = []
                for i, line in enumerate(f):
                    if i >= max_lines:
                        lines.append(f"\n... (truncated at {max_lines} lines)")
                        break
                    lines.append(line)
                return "".join(lines)
        except Exception as e:
            return f"Error reading file: {e}"
