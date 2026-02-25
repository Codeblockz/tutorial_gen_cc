"""Save generated tutorial files and update the database."""

from __future__ import annotations

from pathlib import Path

from langchain_core.messages import SystemMessage

from tutorial_gen.db import TutorialDB
from tutorial_gen.state import PipelineState

TUTORIALS_DIR = Path("tutorials")


def save_tutorial(state: PipelineState) -> dict:
    """Write tutorial files to disk and mark feature as processed."""
    features = state["new_features"]
    idx = state["current_feature_index"]
    feature = features[idx]

    # Create output directory: tutorials/<date>-<slug>/
    dir_name = f"{feature.release_date}-{feature.id}"
    out_dir = TUTORIALS_DIR / dir_name
    out_dir.mkdir(parents=True, exist_ok=True)

    # Write tutorial markdown
    md_path = out_dir / "tutorial.md"
    md_path.write_text(state.get("tutorial_markdown", ""), encoding="utf-8")

    # Write demo script if present
    script = state.get("tutorial_script", "")
    script_name = state.get("tutorial_script_filename", "demo.sh")
    if script:
        script_path = out_dir / script_name
        script_path.write_text(script, encoding="utf-8")
        script_path.chmod(0o755)

    # Update DB
    db = TutorialDB()
    db.mark_feature_processed(feature, str(out_dir))
    db.close()

    return {
        "processed_features": [feature.id],
        "messages": [
            SystemMessage(content=f"Saved tutorial to {out_dir}")
        ],
    }
