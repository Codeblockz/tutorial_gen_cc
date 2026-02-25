"""Script Fixer subagent: repairs scripts that failed validation."""

from __future__ import annotations

import re

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tutorial_gen.prompts.script_fixer import FIXER_SYSTEM_PROMPT, FIXER_USER_PROMPT
from tutorial_gen.state import PipelineState


def _extract_script(text: str) -> str:
    """Extract script content from markdown code blocks if present."""
    match = re.search(r"```(?:bash|sh|python)\n(.*?)```", text, re.DOTALL)
    if match:
        return match.group(1).strip()
    return text.strip()


async def script_fixer_node(state: PipelineState) -> dict:
    """Fix a script that failed validation."""
    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=2048)

    user_prompt = FIXER_USER_PROMPT.format(
        original_script=state.get("tutorial_script", ""),
        validation_output=state.get("validation_output", ""),
        feature_title=state["new_features"][state["current_feature_index"]].title,
    )

    response = await llm.ainvoke([
        SystemMessage(content=FIXER_SYSTEM_PROMPT),
        HumanMessage(content=user_prompt),
    ])

    raw = response.content if isinstance(response.content, str) else str(response.content)
    fixed_script = _extract_script(raw)
    fix_attempts = state.get("fix_attempts", 0) + 1

    return {
        "tutorial_script": fixed_script,
        "validation_passed": False,  # reset for re-validation
        "validation_output": "",
        "fix_attempts": fix_attempts,
        "current_agent": "script_fixer",
        "messages": [
            AIMessage(content=f"[Fixer] Attempt {fix_attempts}: revised script")
        ],
    }
