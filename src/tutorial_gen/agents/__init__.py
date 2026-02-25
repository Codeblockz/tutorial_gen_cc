"""Shared utilities for tutorial generation agents."""
from __future__ import annotations

import re


def extract_script(text: str) -> str:
    """Extract script content from markdown code blocks if present."""
    match = re.search(r"```(?:bash|sh|python)\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()
