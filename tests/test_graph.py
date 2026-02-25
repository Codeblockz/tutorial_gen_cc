"""Tests for graph construction and routing helpers."""
from __future__ import annotations

from langgraph.graph import END

from tutorial_gen.graph import build_graph, _route_next_feature, _route_supervisor
from tutorial_gen.state import Feature


def test_build_graph_compiles():
    """Test that build_graph().compile() succeeds."""
    builder = build_graph()
    compiled = builder.compile()
    assert compiled is not None


def test_build_graph_node_names():
    """Test that all expected nodes are present."""
    builder = build_graph()
    expected_nodes = {
        "fetch_changelog", "diff_features", "route_next_feature",
        "supervisor", "researcher", "writer", "script_generator",
        "validator", "script_fixer", "save_tutorial", "finish",
        "advance_feature",
    }
    # StateGraph stores nodes in builder.nodes
    actual_nodes = set(builder.nodes.keys())
    assert expected_nodes == actual_nodes


def test_route_next_feature_has_more():
    """Test routing when there are more features to process."""
    features = [
        Feature(id="f1", title="F1", changelog_entry="...", release_version="1.0", release_date="2025-01-01"),
        Feature(id="f2", title="F2", changelog_entry="...", release_version="1.0", release_date="2025-01-01"),
    ]
    state = {"new_features": features, "current_feature_index": 0}
    assert _route_next_feature(state) == "supervisor"


def test_route_next_feature_done():
    """Test routing when all features are processed."""
    features = [
        Feature(id="f1", title="F1", changelog_entry="...", release_version="1.0", release_date="2025-01-01"),
    ]
    state = {"new_features": features, "current_feature_index": 1}
    assert _route_next_feature(state) == END


def test_route_next_feature_empty():
    """Test routing with no features."""
    state = {"new_features": [], "current_feature_index": 0}
    assert _route_next_feature(state) == END


def test_route_supervisor_researcher():
    assert _route_supervisor({"next": "researcher"}) == "researcher"


def test_route_supervisor_finish():
    assert _route_supervisor({"next": "FINISH"}) == "finish"


def test_route_supervisor_writer():
    assert _route_supervisor({"next": "writer"}) == "writer"
