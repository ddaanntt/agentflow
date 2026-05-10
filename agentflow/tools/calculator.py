"""Calculator tool for mathematical expressions."""

from __future__ import annotations

import math
from typing import Any

from agentflow.tools.base_tool import BaseTool, ToolParameter


class CalculatorTool(BaseTool):
    name = "calculator"
    description = "Evaluate mathematical expressions. Supports basic arithmetic, trigonometry, logarithms, and more."
    parameters = [
        ToolParameter(
            name="expression",
            type="string",
            description="Mathematical expression to evaluate (e.g., '2 + 3 * 4', 'sqrt(16)', 'sin(pi/2)')",
            required=True,
        ),
    ]

    SAFE_NAMES = {
        "abs": abs,
        "round": round,
        "min": min,
        "max": max,
        "sum": sum,
        "pow": pow,
        "int": int,
        "float": float,
        # Math functions
        "sqrt": math.sqrt,
        "sin": math.sin,
        "cos": math.cos,
        "tan": math.tan,
        "log": math.log,
        "log2": math.log2,
        "log10": math.log10,
        "exp": math.exp,
        "ceil": math.ceil,
        "floor": math.floor,
        "pi": math.pi,
        "e": math.e,
        "inf": math.inf,
    }

    async def execute(self, expression: str = "", **kwargs: Any) -> str:
        if not expression:
            return "Error: expression is required"

        try:
            # Evaluate with restricted namespace
            result = eval(expression, {"__builtins__": {}}, self.SAFE_NAMES)  # noqa: S307
            return str(result)
        except Exception as e:
            return f"Calculation error: {e}"
