"""Tests for the save_tutorial node."""
from __future__ import annotations

import sqlite3
from pathlib import Path
from unittest.mock import patch

from tutorial_gen.nodes.save import save_tutorial
from tutorial_gen.state import Feature


def _make_save_state(tmp_dir: str) -> dict:
    return {
        "new_features": [
            Feature(
                id="test-save-feature",
                title="Test Save Feature",
                changelog_entry="Added test save feature",
                release_version="2.1.60",
                release_date="2025-07-01",
            )
        ],
        "current_feature_index": 0,
        "tutorial_markdown": "# Test Tutorial\n\nThis is a test.",
        "tutorial_script": "#!/bin/bash\necho hello",
        "tutorial_script_filename": "demo.sh",
    }


def test_save_tutorial_writes_files(tmp_path):
    """Test that save_tutorial writes markdown and script files."""
    state = _make_save_state(str(tmp_path))

    with patch("tutorial_gen.nodes.save.TUTORIALS_DIR", tmp_path), \
         patch("tutorial_gen.nodes.save.TutorialDB") as MockDB:
        mock_db = MockDB.return_value
        result = save_tutorial(state)

    # Check tutorial.md was written
    out_dir = tmp_path / "2025-07-01-test-save-feature"
    assert (out_dir / "tutorial.md").exists()
    assert (out_dir / "tutorial.md").read_text() == "# Test Tutorial\n\nThis is a test."

    # Check demo.sh was written with executable permissions
    script_path = out_dir / "demo.sh"
    assert script_path.exists()
    assert script_path.read_text() == "#!/bin/bash\necho hello"
    assert script_path.stat().st_mode & 0o755

    # Check result
    assert result["processed_features"] == ["test-save-feature"]

    # Check DB was called
    mock_db.mark_feature_processed.assert_called_once()
    mock_db.close.assert_called_once()


def test_save_tutorial_no_script(tmp_path):
    """Test save_tutorial when no script is provided."""
    state = _make_save_state(str(tmp_path))
    state["tutorial_script"] = ""

    with patch("tutorial_gen.nodes.save.TUTORIALS_DIR", tmp_path), \
         patch("tutorial_gen.nodes.save.TutorialDB") as MockDB:
        result = save_tutorial(state)

    out_dir = tmp_path / "2025-07-01-test-save-feature"
    assert (out_dir / "tutorial.md").exists()
    assert not (out_dir / "demo.sh").exists()
