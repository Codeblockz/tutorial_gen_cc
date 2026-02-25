"""StateGraph assembly: supervisor + subagents + pre/post processing nodes."""

from __future__ import annotations

from typing import Literal

from langgraph.graph import END, StateGraph

from tutorial_gen.agents.researcher import researcher_node
from tutorial_gen.agents.script_fixer import script_fixer_node
from tutorial_gen.agents.script_generator import script_generator_node
from tutorial_gen.agents.supervisor import supervisor_node
from tutorial_gen.agents.validator import validator_node
from tutorial_gen.agents.writer import writer_node
from tutorial_gen.nodes.diff import diff_features
from tutorial_gen.nodes.fetch import fetch_changelog
from tutorial_gen.nodes.save import save_tutorial
from tutorial_gen.state import PipelineState


# ---------------------------------------------------------------------------
# Routing helpers
# ---------------------------------------------------------------------------

def _route_next_feature(
    state: PipelineState,
) -> Literal["supervisor", "__end__"]:
    """After diff or save, decide whether to process the next feature."""
    features = state.get("new_features", [])
    idx = state.get("current_feature_index", 0)
    if idx < len(features):
        return "supervisor"
    return END


def _route_supervisor(
    state: PipelineState,
) -> Literal[
    "researcher", "writer", "script_generator",
    "validator", "script_fixer", "finish",
]:
    """Route from supervisor to the chosen subagent."""
    return state.get("next", "FINISH").lower()  # type: ignore[return-value]


def _advance_feature(state: PipelineState) -> dict:
    """Advance to the next feature and reset per-feature state."""
    return {
        "current_feature_index": state.get("current_feature_index", 0) + 1,
        "research_context": "",
        "feature_type": "cli",
        "tutorial_markdown": "",
        "tutorial_script": "",
        "tutorial_script_filename": "",
        "validation_output": "",
        "validation_passed": False,
        "fix_attempts": 0,
        "supervisor_iterations": 0,
    }


# ---------------------------------------------------------------------------
# Graph construction
# ---------------------------------------------------------------------------

def build_graph(*, skip_fetch: bool = False) -> StateGraph:
    """Construct the tutorial generation StateGraph.

    Args:
        skip_fetch: When True, omit fetch_changelog and diff_features nodes
            and start the graph at route_next_feature.  This is used when the
            CLI pre-populates new_features (e.g. with --limit).
    """
    builder = StateGraph(PipelineState)

    # -- Pre-supervisor phase ------------------------------------------------
    if not skip_fetch:
        builder.add_node("fetch_changelog", fetch_changelog)
        builder.add_node("diff_features", diff_features)

    # -- Feature loop control ------------------------------------------------
    builder.add_node("route_next_feature", _route_next_feature_node)

    # -- Supervisor ----------------------------------------------------------
    builder.add_node("supervisor", supervisor_node)

    # -- Subagents -----------------------------------------------------------
    builder.add_node("researcher", researcher_node)
    builder.add_node("writer", writer_node)
    builder.add_node("script_generator", script_generator_node)
    builder.add_node("validator", validator_node)
    builder.add_node("script_fixer", script_fixer_node)

    # -- Post-supervisor phase -----------------------------------------------
    builder.add_node("save_tutorial", save_tutorial)
    builder.add_node("finish", _finish_node)
    builder.add_node("advance_feature", _advance_feature)

    # -- Edges: pre-supervisor chain -----------------------------------------
    if not skip_fetch:
        builder.set_entry_point("fetch_changelog")
        builder.add_edge("fetch_changelog", "diff_features")
        builder.add_edge("diff_features", "route_next_feature")
    else:
        builder.set_entry_point("route_next_feature")

    # -- Edges: feature routing ----------------------------------------------
    builder.add_conditional_edges(
        "route_next_feature",
        _route_next_feature,
        {"supervisor": "supervisor", END: END},
    )

    # -- Edges: supervisor → subagents ---------------------------------------
    builder.add_conditional_edges(
        "supervisor",
        _route_supervisor,
        {
            "researcher": "researcher",
            "writer": "writer",
            "script_generator": "script_generator",
            "validator": "validator",
            "script_fixer": "script_fixer",
            "finish": "finish",
        },
    )

    # -- Edges: all subagents → back to supervisor ---------------------------
    for agent in ("researcher", "writer", "script_generator",
                  "validator", "script_fixer"):
        builder.add_edge(agent, "supervisor")

    # -- Edges: finish → save → advance → route_next_feature ----------------
    builder.add_edge("finish", "save_tutorial")
    builder.add_edge("save_tutorial", "advance_feature")
    builder.add_edge("advance_feature", "route_next_feature")

    return builder


# ---------------------------------------------------------------------------
# Thin wrapper nodes
# ---------------------------------------------------------------------------

def _route_next_feature_node(state: PipelineState) -> dict:
    """Passthrough node — routing is done by the conditional edge."""
    return {}


def _finish_node(state: PipelineState) -> dict:
    """Mark the current feature as finished before saving."""
    return {}


# ---------------------------------------------------------------------------
# Compiled graph (for langgraph.json and CLI)
# ---------------------------------------------------------------------------

graph = build_graph().compile()
