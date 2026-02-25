"""Tests for LLM-powered subagents with mocked responses."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tutorial_gen.agents import extract_script
from tutorial_gen.agents.researcher import _extract_feature_type, researcher_node
from tutorial_gen.agents.script_fixer import script_fixer_node
from tutorial_gen.agents.script_generator import script_generator_node
from tutorial_gen.agents.writer import writer_node
from tutorial_gen.state import Feature


def _make_state(**overrides) -> dict:
    base = {
        "messages": [],
        "new_features": [
            Feature(
                id="test-feature",
                title="Added --turbo flag",
                changelog_entry="Added --turbo flag for faster processing",
                release_version="2.1.58",
                release_date="2025-06-15",
            )
        ],
        "current_feature_index": 0,
        "research_context": "This is a CLI flag feature.",
        "feature_type": "cli",
        "tutorial_markdown": "# Tutorial\nSome content",
        "tutorial_script": "",
        "tutorial_script_filename": "",
    }
    base.update(overrides)
    return base


# -- Researcher tests -------------------------------------------------------

def test_extract_feature_type_cli():
    assert _extract_feature_type("FEATURE_TYPE: cli\nSUMMARY: ...") == "cli"


def test_extract_feature_type_ide():
    assert _extract_feature_type("FEATURE_TYPE: ide\nSUMMARY: ...") == "ide"


def test_extract_feature_type_default():
    assert _extract_feature_type("no type here") == "cli"


@pytest.mark.asyncio
async def test_researcher_node():
    mock_response = MagicMock()
    mock_response.content = "FEATURE_TYPE: config\nSUMMARY: A config feature."

    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(return_value=mock_response)

    with patch("tutorial_gen.agents.researcher.ChatAnthropic", return_value=mock_llm):
        result = await researcher_node(_make_state())

    assert result["feature_type"] == "config"
    assert "config" in result["research_context"].lower()


# -- Script extraction tests ------------------------------------------------

def test_extract_script_from_code_block():
    text = "Here is the script:\n```bash\necho hello\n```\nDone."
    assert extract_script(text) == "echo hello"


def test_extract_script_plain():
    text = "echo hello"
    assert extract_script(text) == "echo hello"


# -- Writer tests ------------------------------------------------------------

@pytest.mark.asyncio
async def test_writer_node():
    mock_response = MagicMock()
    mock_response.content = "# Tutorial\n\nStep 1: Run `claude --turbo`"

    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(return_value=mock_response)

    with patch("tutorial_gen.agents.writer.ChatAnthropic", return_value=mock_llm):
        result = await writer_node(_make_state())

    assert result["tutorial_markdown"]
    assert result["current_agent"] == "writer"


# -- Script generator tests -------------------------------------------------

@pytest.mark.asyncio
async def test_script_generator_node():
    mock_response = MagicMock()
    mock_response.content = "```bash\n#!/bin/bash\necho test\n```"

    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(return_value=mock_response)

    with patch("tutorial_gen.agents.script_generator.ChatAnthropic", return_value=mock_llm):
        result = await script_generator_node(_make_state())

    assert "#!/bin/bash" in result["tutorial_script"]
    assert result["tutorial_script_filename"] == "demo.sh"


# -- Script fixer tests -----------------------------------------------------

@pytest.mark.asyncio
async def test_script_fixer_node():
    mock_response = MagicMock()
    mock_response.content = "```bash\n#!/bin/bash\necho fixed\n```"

    mock_llm = AsyncMock()
    mock_llm.ainvoke = AsyncMock(return_value=mock_response)

    state = _make_state(
        tutorial_script="#!/bin/bash\necho broken",
        validation_output="Error: command not found",
        fix_attempts=0,
    )

    with patch("tutorial_gen.agents.script_fixer.ChatAnthropic", return_value=mock_llm):
        result = await script_fixer_node(state)

    assert result["fix_attempts"] == 1
    assert result["validation_passed"] is False
    assert "#!/bin/bash" in result["tutorial_script"]
    assert "echo fixed" in result["tutorial_script"]
