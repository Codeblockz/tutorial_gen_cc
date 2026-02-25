"""Tests for the script validator."""

from __future__ import annotations

import pytest

from tutorial_gen.agents.validator import validator_node


@pytest.mark.asyncio
async def test_validator_passing_script():
    """A simple echo script should pass validation."""
    state = {
        "tutorial_script": "#!/bin/bash\nset -euo pipefail\necho 'hello world'",
        "tutorial_script_filename": "demo.sh",
        "messages": [],
    }
    result = await validator_node(state)
    assert result["validation_passed"] is True
    assert "hello world" in result["validation_output"]


@pytest.mark.asyncio
async def test_validator_failing_script():
    """A script with a bad command should fail validation."""
    state = {
        "tutorial_script": "#!/bin/bash\nset -euo pipefail\nnonexistent_command_xyz",
        "tutorial_script_filename": "demo.sh",
        "messages": [],
    }
    result = await validator_node(state)
    assert result["validation_passed"] is False


@pytest.mark.asyncio
async def test_validator_empty_script():
    """Empty script should fail gracefully."""
    state = {
        "tutorial_script": "",
        "tutorial_script_filename": "demo.sh",
        "messages": [],
    }
    result = await validator_node(state)
    assert result["validation_passed"] is False
    assert "No script" in result["validation_output"]
