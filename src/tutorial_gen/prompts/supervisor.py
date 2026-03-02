"""Supervisor system prompt and agent descriptions."""

from __future__ import annotations

AGENT_DESCRIPTIONS = {
    "researcher": (
        "Feature Researcher: Understands what the feature does by reading "
        "the changelog entry and any available documentation. Classifies the "
        "feature type (cli, config, mcp_plugin, sdk, ide)."
    ),
    "writer": (
        "Tutorial Writer: Generates a markdown tutorial with bash/shell "
        "command examples showing how to use the feature with the `claude` CLI."
    ),
    "script_generator": (
        "Script Generator: Produces a standalone .sh bash script that "
        "demonstrates the feature using `claude` CLI commands. Supports "
        "session chaining with `--resume` for multi-step features."
    ),
    "validator": (
        "Script Validator: Uses a Deep Agent to execute the generated "
        "script step-by-step in a sandboxed temp directory, pinpointing "
        "failures. Requires `claude` CLI installed."
    ),
    "script_fixer": (
        "Script Fixer: Takes validation errors and the original script, "
        "produces a corrected version."
    ),
}

SUPERVISOR_SYSTEM_PROMPT = """\
You are the supervisor of a tutorial generation pipeline for Claude Code features.
Your job is to route work to the correct subagent based on the current state.

## Available Agents
{agent_list}

## Routing Rules (follow in order)
1. No research yet (research_context is empty) → route to "researcher"
2. Research done, no tutorial markdown yet → route to "writer"
3. Tutorial written, no demo script yet → route to "script_generator"
4. Script generated, not yet validated → route to "validator"
5. Validation failed AND fix_attempts < 3 → route to "script_fixer"
6. Validation passed OR fix_attempts >= 3 → route to "FINISH"
7. Feature type is "ide" (cannot be validated) → skip validation, route to "FINISH"

## Current Feature
Title: {feature_title}
Changelog entry: {changelog_entry}
Feature type: {feature_type}

## Current State
- Research context: {has_research}
- Tutorial markdown: {has_tutorial}
- Demo script: {has_script}
- Validation passed: {validation_passed}
- Fix attempts: {fix_attempts}

Respond with your routing decision.
"""


def build_supervisor_prompt(state: dict) -> str:
    """Build the supervisor prompt with current state context."""
    features = state.get("new_features", [])
    idx = state.get("current_feature_index", 0)
    feature = features[idx] if features else None

    agent_list = "\n".join(
        f"- **{name}**: {desc}" for name, desc in AGENT_DESCRIPTIONS.items()
    )

    return SUPERVISOR_SYSTEM_PROMPT.format(
        agent_list=agent_list,
        feature_title=feature.title if feature else "N/A",
        changelog_entry=feature.changelog_entry if feature else "N/A",
        feature_type=state.get("feature_type", "unknown"),
        has_research="present" if state.get("research_context") else "empty",
        has_tutorial="present" if state.get("tutorial_markdown") else "empty",
        has_script="present" if state.get("tutorial_script") else "empty",
        validation_passed=state.get("validation_passed", False),
        fix_attempts=state.get("fix_attempts", 0),
    )
