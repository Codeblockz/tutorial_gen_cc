"""Fetch CHANGELOG.md from the Claude Code GitHub repo."""

from __future__ import annotations

import httpx
from langchain_core.messages import SystemMessage

from tutorial_gen.state import PipelineState

CHANGELOG_URL = "https://raw.githubusercontent.com/anthropics/claude-code/refs/heads/main/CHANGELOG.md"


async def fetch_changelog(state: PipelineState) -> dict:
    """Fetch the latest CHANGELOG.md content from GitHub."""
    async with httpx.AsyncClient() as client:
        resp = await client.get(CHANGELOG_URL, follow_redirects=True, timeout=30)
        resp.raise_for_status()
        raw = resp.text

    return {
        "raw_changelog": raw,
        "messages": [
            SystemMessage(content=f"Fetched CHANGELOG.md ({len(raw)} chars)")
        ],
    }
