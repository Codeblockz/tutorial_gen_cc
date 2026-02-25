"""Script Generator subagent: creates executable demo scripts."""

from __future__ import annotations

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tutorial_gen.prompts.script_generator import (
    SCRIPT_GEN_SYSTEM_PROMPT,
    SCRIPT_GEN_USER_PROMPT,
)
from tutorial_gen.state import PipelineState


def _extract_script(text: str) -> str:
    """Extract script content from markdown code blocks if present."""
    # Try to extract from ```bash or ```sh code blocks
    match = re.search(r"```(?:bash|sh)\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    # If no code block, treat the whole response as the script
    return text.strip()


def _get_script_filename(feature_type: str) -> str:
    """Determine script filename based on feature type."""
    if feature_type == "sdk":
        return "demo.py"
    return "demo.sh"


async def script_generator_node(state: PipelineState) -> dict:
    """Generate an executable demo script for the current feature."""
    features = state["new_features"]
    idx = state["current_feature_index"]
    feature = features[idx]
    feature_type = state.get("feature_type", "cli")

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=2048)

    user_prompt = SCRIPT_GEN_USER_PROMPT.format(
        title=feature.title,
        changelog_entry=feature.changelog_entry,
        feature_type=feature_type,
        research_context=state.get("research_context", ""),
        tutorial_markdown=state.get("tutorial_markdown", ""),
    )

    response = await llm.ainvoke([
        SystemMessage(content=SCRIPT_GEN_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])

    raw = response.content if isinstance(response.content, str) else str(response.content)
    script = _extract_script(raw)
    filename = _get_script_filename(feature_type)

    return {
        "tutorial_script": script,
        "tutorial_script_filename": filename,
        "current_agent": "script_generator",
        "messages": [
            AIMessage(content=f"[ScriptGen] Generated {filename} for: {feature.title}")
        ],
    }
