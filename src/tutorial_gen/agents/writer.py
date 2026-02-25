"""Tutorial Writer subagent: generates markdown tutorials with CLI examples."""

from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tutorial_gen.prompts.writer import WRITER_SYSTEM_PROMPT, WRITER_USER_PROMPT
from tutorial_gen.state import PipelineState


async def writer_node(state: PipelineState) -> dict:
    """Generate a markdown tutorial for the current feature."""
    features = state["new_features"]
    idx = state["current_feature_index"]
    feature = features[idx]

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=4096)

    user_prompt = WRITER_USER_PROMPT.format(
        title=feature.title,
        changelog_entry=feature.changelog_entry,
        release_version=feature.release_version,
        feature_type=state.get("feature_type", "cli"),
        research_context=state.get("research_context", ""),
    )

    response = await llm.ainvoke([
        SystemMessage(content=WRITER_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])

    tutorial_md = response.content if isinstance(response.content, str) else str(response.content)

    return {
        "tutorial_markdown": tutorial_md,
        "current_agent": "writer",
        "messages": [
            AIMessage(content=f"[Writer] Generated tutorial for: {feature.title}")
        ],
    }
