"""Feature Researcher subagent: analyzes changelog entries and classifies features."""

from __future__ import annotations

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tutorial_gen.prompts.researcher import RESEARCHER_SYSTEM_PROMPT, RESEARCHER_USER_PROMPT
from tutorial_gen.state import FeatureType, PipelineState


def _extract_feature_type(text: str) -> FeatureType:
    """Parse feature type from researcher output."""
    match = re.search(r"FEATURE_TYPE:\s*(cli|config|mcp_plugin|sdk|ide)", text, re.IGNORECASE)
    if match:
        val = match.group(1).lower()
        if val in ("cli", "config", "mcp_plugin", "sdk", "ide"):
            return val  # type: ignore[return-value]
    return "cli"


async def researcher_node(state: PipelineState) -> dict:
    """Research a feature and classify its type."""
    features = state["new_features"]
    idx = state["current_feature_index"]
    feature = features[idx]

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=1024)

    user_prompt = RESEARCHER_USER_PROMPT.format(
        title=feature.title,
        changelog_entry=feature.changelog_entry,
        release_version=feature.release_version,
    )

    response = await llm.ainvoke([
        SystemMessage(content=RESEARCHER_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])

    research_text = response.content if isinstance(response.content, str) else str(response.content)
    feature_type = _extract_feature_type(research_text)

    return {
        "research_context": research_text,
        "feature_type": feature_type,
        "current_agent": "researcher",
        "messages": [
            AIMessage(content=f"[Researcher] Classified as '{feature_type}': {feature.title}")
        ],
    }
