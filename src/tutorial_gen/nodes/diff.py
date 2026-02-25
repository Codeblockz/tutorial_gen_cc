"""Parse CHANGELOG.md and extract new features not yet processed."""

from __future__ import annotations

import re
from datetime import datetime

from langchain_core.messages import SystemMessage

from tutorial_gen.db import TutorialDB
from tutorial_gen.state import Feature, PipelineState


def _slugify(text: str) -> str:
    """Create a URL-safe slug from text."""
    slug = text.lower().strip()
    slug = re.sub(r"[^a-z0-9\s-]", "", slug)
    slug = re.sub(r"[\s-]+", "-", slug)
    return slug[:80]


def _parse_releases(changelog: str) -> list[dict]:
    """Parse changelog into a list of releases with their features.

    Expects format like:
    ## x.y.z

    Release date: YYYY-MM-DD (or similar date line)

    - Feature description
    - Another feature
    """
    releases = []
    # Match version headers: ## x.y.z or ## [x.y.z]
    version_pattern = re.compile(r"^##\s+\[?(\d+\.\d+\.\d+)\]?", re.MULTILINE)
    splits = version_pattern.split(changelog)

    # splits: [preamble, version1, body1, version2, body2, ...]
    for i in range(1, len(splits) - 1, 2):
        version = splits[i]
        body = splits[i + 1].strip()

        # Try to extract date from body
        date_match = re.search(
            r"(\d{4}-\d{2}-\d{2})", body[:200]
        )
        release_date = date_match.group(1) if date_match else datetime.now().strftime("%Y-%m-%d")

        # Extract bullet features (lines starting with - or *)
        features = []
        for line in body.split("\n"):
            stripped = line.strip()
            if stripped.startswith(("- ", "* ")):
                feature_text = stripped[2:].strip()
                if feature_text:
                    features.append(feature_text)

        if features:
            releases.append({
                "version": version,
                "date": release_date,
                "features": features,
            })

    return releases


def diff_features(state: PipelineState) -> dict:
    """Extract new features from the changelog that haven't been processed yet."""
    raw = state["raw_changelog"]
    releases = _parse_releases(raw)

    db = TutorialDB()
    new_features: list[Feature] = []

    for release in releases:
        for feat_text in release["features"]:
            feat_id = _slugify(feat_text)
            if not feat_id:
                continue
            if db.is_feature_processed(feat_id):
                continue
            new_features.append(
                Feature(
                    id=feat_id,
                    title=feat_text,
                    changelog_entry=feat_text,
                    release_version=release["version"],
                    release_date=release["date"],
                )
            )

    db.close()

    return {
        "new_features": new_features,
        "current_feature_index": 0,
        "messages": [
            SystemMessage(
                content=f"Found {len(new_features)} new features across {len(releases)} releases"
            )
        ],
    }
