"""State schema and models for the tutorial generation pipeline."""

from __future__ import annotations

import operator
from typing import Annotated, Literal

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages
from pydantic import BaseModel, Field
from typing_extensions import TypedDict


class Feature(BaseModel):
    """A single feature extracted from the changelog."""

    id: str = Field(description="URL-safe slug derived from changelog entry")
    title: str = Field(description="Human-readable feature name")
    changelog_entry: str = Field(description="Raw changelog text for this feature")
    release_version: str = Field(description="Release version, e.g. '2.1.56'")
    release_date: str = Field(description="ISO date of the release")


class RouteDecision(BaseModel):
    """Structured output for supervisor routing decisions."""

    next_agent: Literal[
        "researcher", "writer", "script_generator",
        "validator", "script_fixer", "FINISH",
    ] = Field(description="Which agent to invoke next")
    reasoning: str = Field(description="Why this routing decision was made")


FeatureType = Literal["cli", "config", "mcp_plugin", "sdk", "ide"]


class PipelineState(TypedDict):
    """Full state for the tutorial generation pipeline."""

    # Message history for supervisor pattern
    messages: Annotated[list[BaseMessage], add_messages]

    # Supervisor routing
    next: Literal[
        "researcher", "writer", "script_generator",
        "validator", "script_fixer", "FINISH",
    ]
    current_agent: str

    # Changelog fetching (pre-supervisor phase)
    raw_changelog: str

    # Feature processing
    new_features: list[Feature]
    current_feature_index: int

    # Research output
    research_context: str

    # Feature classification
    feature_type: FeatureType

    # Tutorial generation
    tutorial_markdown: str
    tutorial_script: str
    tutorial_script_filename: str

    # Validation
    validation_output: str
    validation_passed: bool
    fix_attempts: int

    # Loop prevention
    supervisor_iterations: int

    # Results tracking
    processed_features: Annotated[list[str], operator.add]
    errors: Annotated[list[str], operator.add]
