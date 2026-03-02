"""Tests for the script validator."""

from __future__ import annotations

import asyncio
import os
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from tutorial_gen.agents.validator import (
    _build_sanitized_env,
    _parse_validation_result,
    validator_node,
)


# ---------------------------------------------------------------------------
# Unit tests for _build_sanitized_env
# ---------------------------------------------------------------------------

class TestBuildSanitizedEnv:
    def test_path_includes_local_bin(self):
        env = _build_sanitized_env()
        local_bin = os.path.join(os.path.expanduser("~"), ".local", "bin")
        assert local_bin in env["PATH"].split(os.pathsep)

    def test_no_api_keys(self):
        with patch.dict(os.environ, {
            "ANTHROPIC_API_KEY": "sk-secret",
            "GITHUB_TOKEN": "ghp-secret",
            "LANGSMITH_API_KEY": "ls-secret",
        }):
            env = _build_sanitized_env()
            assert "ANTHROPIC_API_KEY" not in env
            assert "GITHUB_TOKEN" not in env
            assert "LANGSMITH_API_KEY" not in env

    def test_includes_essential_vars(self):
        with patch.dict(os.environ, {"HOME": "/home/test", "USER": "test"}):
            env = _build_sanitized_env()
            assert env["HOME"] == "/home/test"
            assert env["USER"] == "test"

    def test_missing_optional_vars_skipped(self):
        with patch.dict(os.environ, {}, clear=True):
            # Patch PATH so it doesn't fail
            with patch.dict(os.environ, {"PATH": "/usr/bin"}):
                env = _build_sanitized_env()
                assert "SHELL" not in env
                assert "TERM" not in env


# ---------------------------------------------------------------------------
# Unit tests for _parse_validation_result
# ---------------------------------------------------------------------------

class TestParseValidationResult:
    def test_pass(self):
        text = "Some output...\nVALIDATION_RESULT: PASS\nSteps: 3/3 passed"
        assert _parse_validation_result(text) is True

    def test_fail(self):
        text = "VALIDATION_RESULT: FAIL\nFailed step: 2 - bad command"
        assert _parse_validation_result(text) is False

    def test_missing_block(self):
        text = "The script ran but no structured output was given."
        assert _parse_validation_result(text) is False

    def test_pass_with_extra_whitespace(self):
        text = "VALIDATION_RESULT:  PASS"
        assert _parse_validation_result(text) is True


# ---------------------------------------------------------------------------
# Integration tests for validator_node (mocked Deep Agent)
# ---------------------------------------------------------------------------

def _make_mock_agent(content: str):
    """Create a mock agent that returns the given content as its last message."""
    mock_msg = MagicMock()
    mock_msg.content = content
    mock_agent = MagicMock()
    mock_agent.ainvoke = AsyncMock(return_value={"messages": [mock_msg]})
    return mock_agent


def _base_state(**overrides):
    state = {
        "tutorial_script": "#!/bin/bash\necho hello",
        "tutorial_script_filename": "demo.sh",
        "tutorial_markdown": "# Tutorial\nRun the script.",
        "messages": [],
    }
    state.update(overrides)
    return state


class TestValidatorNode:
    @pytest.mark.asyncio
    async def test_passing_script(self):
        mock_agent = _make_mock_agent("VALIDATION_RESULT: PASS\nSteps: 1/1 passed")

        with patch("deepagents.create_deep_agent", return_value=mock_agent), \
             patch("deepagents.backends.LocalShellBackend"):
            result = await validator_node(_base_state())

        assert result["validation_passed"] is True
        assert "PASSED" in result["messages"][0].content

    @pytest.mark.asyncio
    async def test_failing_script(self):
        mock_agent = _make_mock_agent(
            "VALIDATION_RESULT: FAIL\nFailed step: 1 - command not found"
        )

        with patch("deepagents.create_deep_agent", return_value=mock_agent), \
             patch("deepagents.backends.LocalShellBackend"):
            result = await validator_node(_base_state())

        assert result["validation_passed"] is False
        assert "FAILED" in result["messages"][0].content

    @pytest.mark.asyncio
    async def test_empty_script(self):
        result = await validator_node(_base_state(tutorial_script=""))
        assert result["validation_passed"] is False
        assert "No script" in result["validation_output"]

    @pytest.mark.asyncio
    async def test_timeout(self):
        mock_agent = MagicMock()
        mock_agent.ainvoke = AsyncMock(side_effect=asyncio.TimeoutError)

        with patch("deepagents.create_deep_agent", return_value=mock_agent), \
             patch("deepagents.backends.LocalShellBackend"):
            result = await validator_node(_base_state())

        assert result["validation_passed"] is False
        assert "timed out" in result["validation_output"]

    @pytest.mark.asyncio
    async def test_exception_handling(self):
        mock_agent = MagicMock()
        mock_agent.ainvoke = AsyncMock(side_effect=RuntimeError("backend crashed"))

        with patch("deepagents.create_deep_agent", return_value=mock_agent), \
             patch("deepagents.backends.LocalShellBackend"):
            result = await validator_node(_base_state())

        assert result["validation_passed"] is False
        assert "backend crashed" in result["validation_output"]

    @pytest.mark.asyncio
    async def test_current_agent_set(self):
        mock_agent = _make_mock_agent("VALIDATION_RESULT: PASS")

        with patch("deepagents.create_deep_agent", return_value=mock_agent), \
             patch("deepagents.backends.LocalShellBackend"):
            result = await validator_node(_base_state())

        assert result["current_agent"] == "validator"
