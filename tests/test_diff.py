"""Tests for the changelog diffing node."""

from __future__ import annotations

from pathlib import Path

from tutorial_gen.db import TutorialDB
from tutorial_gen.nodes.diff import _parse_releases, _slugify, diff_features
from tutorial_gen.state import Feature


def test_slugify():
    assert _slugify("Added `--turbo` flag") == "added-turbo-flag"
    assert _slugify("Hello World!") == "hello-world"
    assert _slugify("") == ""


def test_parse_releases(sample_changelog: str):
    releases = _parse_releases(sample_changelog)
    assert len(releases) == 2

    first = releases[0]
    assert first["version"] == "2.1.58"
    assert first["date"] == "2025-06-15"
    assert len(first["features"]) == 3

    second = releases[1]
    assert second["version"] == "2.1.57"
    assert len(second["features"]) == 2


def test_diff_features_all_new(sample_changelog: str, tmp_db: TutorialDB, monkeypatch):
    """All features should be returned when DB is empty."""
    monkeypatch.setattr("tutorial_gen.nodes.diff.TutorialDB", lambda: tmp_db)

    result = diff_features({"raw_changelog": sample_changelog})
    features = result["new_features"]

    assert len(features) == 5
    assert all(isinstance(f, Feature) for f in features)
    assert result["current_feature_index"] == 0


def test_diff_features_skips_processed(sample_changelog: str, tmp_db: TutorialDB, monkeypatch):
    """Already-processed features should be filtered out."""
    monkeypatch.setattr("tutorial_gen.nodes.diff.TutorialDB", lambda: tmp_db)

    # Mark one feature as processed
    feat = Feature(
        id="added-turbo-flag-for-faster-processing",
        title="test",
        changelog_entry="test",
        release_version="2.1.58",
        release_date="2025-06-15",
    )
    tmp_db.mark_feature_processed(feat, "/tmp/test")

    result = diff_features({"raw_changelog": sample_changelog})
    ids = [f.id for f in result["new_features"]]
    assert "added-turbo-flag-for-faster-processing" not in ids
