"""Tests for the supervisor routing logic."""

from __future__ import annotations

from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tutorial_gen.agents.supervisor import supervisor_node
from tutorial_gen.state import Feature, RouteDecision


def _make_state(**overrides) -> dict:
    """Create a minimal PipelineState dict for testing."""
    base = {
        "messages": [],
        "next": "",
        "current_agent": "",
        "raw_changelog": "",
        "latest_release_sha": "",
        "new_features": [
            Feature(
                id="test-feature",
                title="Test feature",
                changelog_entry="Test changelog",
                release_version="1.0.0",
                release_date="2025-01-01",
            )
        ],
        "current_feature_index": 0,
        "research_context": "",
        "feature_type": "cli",
        "tutorial_markdown": "",
        "tutorial_script": "",
        "tutorial_script_filename": "",
        "validation_output": "",
        "validation_passed": False,
        "fix_attempts": 0,
        "supervisor_iterations": 0,
        "processed_features": [],
        "errors": [],
    }
    base.update(overrides)
    return base


@pytest.mark.asyncio
async def test_supervisor_max_iterations():
    """Supervisor should return FINISH when max iterations reached."""
    state = _make_state(supervisor_iterations=15)
    result = await supervisor_node(state)
    assert result["next"] == "FINISH"


@pytest.mark.asyncio
async def test_supervisor_routes_to_researcher():
    """Supervisor should route to researcher when no research exists."""
    mock_decision = RouteDecision(next_agent="researcher", reasoning="No research yet")

    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_structured.ainvoke = AsyncMock(return_value=mock_decision)
    mock_llm.with_structured_output.return_value = mock_structured

    with patch("tutorial_gen.agents.supervisor.ChatAnthropic", return_value=mock_llm):
        state = _make_state()
        result = await supervisor_node(state)

    assert result["next"] == "researcher"
    assert result["supervisor_iterations"] == 1


@pytest.mark.asyncio
async def test_supervisor_routes_to_finish():
    """Supervisor should route to FINISH when validation passed."""
    mock_decision = RouteDecision(next_agent="FINISH", reasoning="Validation passed")

    mock_llm = MagicMock()
    mock_structured = MagicMock()
    mock_structured.ainvoke = AsyncMock(return_value=mock_decision)
    mock_llm.with_structured_output.return_value = mock_structured

    with patch("tutorial_gen.agents.supervisor.ChatAnthropic", return_value=mock_llm):
        state = _make_state(
            research_context="done",
            tutorial_markdown="done",
            tutorial_script="done",
            validation_passed=True,
        )
        result = await supervisor_node(state)

    assert result["next"] == "FINISH"
