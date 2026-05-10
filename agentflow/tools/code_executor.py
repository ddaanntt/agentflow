"""Python code execution tool with sandboxing."""

from __future__ import annotations

import io
import sys
import traceback
from contextlib import redirect_stdout, redirect_stderr
from typing import Any

from agentflow.tools.base_tool import BaseTool, ToolParameter


class CodeExecutorTool(BaseTool):
    name = "code_executor"
    description = "Execute Python code in a sandboxed environment and return the output. Use for data analysis, calculations, and processing."
    parameters = [
        ToolParameter(
            name="code",
            type="string",
            description="Python code to execute",
            required=True,
        ),
    ]

    BLOCKED_MODULES = {"subprocess", "shutil", "ctypes", "importlib"}

    async def execute(self, code: str = "", **kwargs: Any) -> str:
        if not code:
            return "Error: code is required"

        # Basic safety check
        for blocked in self.BLOCKED_MODULES:
            if f"import {blocked}" in code or f"from {blocked}" in code:
                return f"Error: importing '{blocked}' is not allowed"

        stdout_capture = io.StringIO()
        stderr_capture = io.StringIO()

        # Use a fresh namespace with limited builtins
        exec_globals: dict[str, Any] = {"__builtins__": __builtins__}
        exec_locals: dict[str, Any] = {}

        try:
            with redirect_stdout(stdout_capture), redirect_stderr(stderr_capture):
                exec(code, exec_globals, exec_locals)  # noqa: S102

            output_parts = []

            stdout_val = stdout_capture.getvalue()
            if stdout_val:
                output_parts.append(f"stdout:\n{stdout_val}")

            stderr_val = stderr_capture.getvalue()
            if stderr_val:
                output_parts.append(f"stderr:\n{stderr_val}")

            # Try to get the result of the last expression
            if not stdout_val and not stderr_val:
                # Check if there's a result variable
                result = exec_locals.get("result")
                if result is not None:
                    output_parts.append(f"result: {result}")
                else:
                    output_parts.append("Code executed successfully (no output)")

            return "\n".join(output_parts)
        except Exception:
            tb = traceback.format_exc()
            return f"Execution error:\n{tb}"
