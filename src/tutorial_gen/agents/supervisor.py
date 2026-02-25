"""Supervisor node: routes work to the appropriate subagent."""

from __future__ import annotations

from langchain_anthropic import ChatAnthropic
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage

from tutorial_gen.prompts.supervisor import build_supervisor_prompt
from tutorial_gen.state import PipelineState, RouteDecision


async def supervisor_node(state: PipelineState) -> dict:
    """Decide which agent to invoke next based on current state."""
    iterations = state.get("supervisor_iterations", 0) + 1

    # Hard limit on supervisor loops
    if iterations > 15:
        return {
            "next": "FINISH",
            "supervisor_iterations": iterations,
            "current_agent": "supervisor",
            "messages": [
                AIMessage(content="[Supervisor] Max iterations reached, finishing")
            ],
        }

    # Build prompt with current state
    prompt = build_supervisor_prompt(state)

    llm = ChatAnthropic(model="claude-sonnet-4-20250514", max_tokens=256)
    structured_llm = llm.with_structured_output(RouteDecision)

    decision: RouteDecision = await structured_llm.ainvoke([
        SystemMessage(content=prompt),
        HumanMessage(content="Decide which agent to route to next."),
    ])

    return {
        "next": decision.next_agent,
        "supervisor_iterations": iterations,
        "current_agent": "supervisor",
        "messages": [
            AIMessage(
                content=f"[Supervisor] → {decision.next_agent}: {decision.reasoning}"
            )
        ],
    }
