"""Shared test fixtures."""

from __future__ import annotations

import sqlite3
import textwrap
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock

import pytest

from tutorial_gen.db import TutorialDB
from tutorial_gen.state import Feature

SAMPLE_CHANGELOG = textwrap.dedent("""\
    # Changelog

    ## 2.1.58

    Release date: 2025-06-15

    - Added `--turbo` flag for faster processing
    - New `claude mcp serve` command for local MCP servers
    - Fixed crash when config file is missing

    ## 2.1.57

    Release date: 2025-06-10

    - Improved VS Code extension sidebar
    - Added `claude config export` command
""")


@pytest.fixture
def sample_changelog() -> str:
    return SAMPLE_CHANGELOG


@pytest.fixture
def sample_feature() -> Feature:
    return Feature(
        id="added-turbo-flag-for-faster-processing",
        title="Added `--turbo` flag for faster processing",
        changelog_entry="Added `--turbo` flag for faster processing",
        release_version="2.1.58",
        release_date="2025-06-15",
    )


@pytest.fixture
def tmp_db(tmp_path: Path) -> TutorialDB:
    db = TutorialDB(db_path=tmp_path / "test.db")
    db.init_db()
    yield db
    db.close()


@pytest.fixture
def mock_llm_response():
    """Factory for creating mock LLM responses."""
    def _make(content: str):
        mock = MagicMock()
        mock.content = content
        return mock
    return _make
