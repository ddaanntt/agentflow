"""Prompt template management."""

from __future__ import annotations

from string import Template
from typing import Any


class PromptTemplate:
    """A simple prompt template with variable substitution."""

    def __init__(self, template: str, required_vars: list[str] | None = None):
        self._template = template
        self._required_vars = required_vars or []
        self._validate_vars()

    def _validate_vars(self) -> None:
        tmpl = Template(self._template)
        # Check that all required vars appear in the template
        for var in self._required_vars:
            if f"${{{var}}}" not in self._template and f"$${var}" not in self._template:
                raise ValueError(f"Required variable '{var}' not found in template")

    def render(self, **kwargs: Any) -> str:
        """Render the template with given variables."""
        missing = [v for v in self._required_vars if v not in kwargs]
        if missing:
            raise ValueError(f"Missing required variables: {missing}")
        return Template(self._template).safe_substitute(**kwargs)

    @classmethod
    def from_file(cls, path: str, required_vars: list[str] | None = None) -> PromptTemplate:
        """Load a template from a file."""
        with open(path, encoding="utf-8") as f:
            return cls(f.read(), required_vars)
