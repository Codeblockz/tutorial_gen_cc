"""Script Validator subagent: uses a Deep Agent to execute and validate demo scripts."""

from __future__ import annotations

import asyncio
import os
import re
import tempfile
from pathlib import Path

from langchain_core.messages import AIMessage

from tutorial_gen.prompts.validator import VALIDATOR_SYSTEM_PROMPT, VALIDATOR_USER_PROMPT
from tutorial_gen.state import PipelineState

VALIDATION_TIMEOUT = 300  # seconds (outer timeout for the whole agent run)

# Environment variables to strip from the validation environment
_STRIPPED_ENV_KEYS = {"ANTHROPIC_API_KEY", "GITHUB_TOKEN", "LANGSMITH_API_KEY"}


def _build_sanitized_env() -> dict[str, str]:
    """Build a minimal environment for script validation.

    Includes PATH (with ~/.local/bin for claude CLI), HOME, USER, SHELL,
    TERM, and LANG. Strips API keys and other sensitive variables.
    """
    env: dict[str, str] = {}

    # Always include PATH, ensuring ~/.local/bin is present for claude CLI
    path = os.environ.get("PATH", "/usr/bin:/bin")
    local_bin = str(Path.home() / ".local" / "bin")
    if local_bin not in path.split(os.pathsep):
        path = f"{local_bin}{os.pathsep}{path}"
    env["PATH"] = path

    # Include essential environment variables if present
    for key in ("HOME", "USER", "SHELL", "TERM", "LANG"):
        val = os.environ.get(key)
        if val is not None:
            env[key] = val

    return env


def _parse_validation_result(text: str) -> bool:
    """Parse VALIDATION_RESULT: PASS|FAIL from the agent's output.

    Returns True if PASS, False if FAIL or if the block is missing.
    """
    match = re.search(r"VALIDATION_RESULT:\s*(PASS|FAIL)", text)
    if match is None:
        return False
    return match.group(1) == "PASS"


async def validator_node(state: PipelineState) -> dict:
    """Execute the generated script via a Deep Agent and validate it."""
    script = state.get("tutorial_script", "")
    filename = state.get("tutorial_script_filename", "demo.sh")
    tutorial_md = state.get("tutorial_markdown", "")

    if not script:
        return {
            "validation_passed": False,
            "validation_output": "No script to validate",
            "current_agent": "validator",
            "messages": [AIMessage(content="[Validator] No script to validate")],
        }

    # Lazy imports so the module loads without deepagents installed (for tests)
    from deepagents import create_deep_agent
    from deepagents.backends import LocalShellBackend

    temp_dir = tempfile.mkdtemp(prefix="tutgen_validate_")

    try:
        sanitized_env = _build_sanitized_env()

        backend = LocalShellBackend(
            root_dir=temp_dir,
            env=sanitized_env,
        )

        agent = create_deep_agent(
            model="anthropic:claude-sonnet-4-5-20250929",
            system_prompt=VALIDATOR_SYSTEM_PROMPT,
            backend=backend,
        )

        user_prompt = VALIDATOR_USER_PROMPT.format(
            tutorial_markdown=tutorial_md,
            tutorial_script=script,
            script_filename=filename,
        )

        result = await asyncio.wait_for(
            agent.ainvoke({"messages": [{"role": "user", "content": user_prompt}]}),
            timeout=VALIDATION_TIMEOUT,
        )

        last_message = result["messages"][-1]
        output = last_message.content if hasattr(last_message, "content") else str(last_message)
        passed = _parse_validation_result(output)

    except asyncio.TimeoutError:
        passed = False
        output = f"Validation timed out after {VALIDATION_TIMEOUT}s"
    except Exception as e:
        passed = False
        output = f"Validation error: {e}"
    finally:
        # Clean up temp directory
        import shutil
        shutil.rmtree(temp_dir, ignore_errors=True)

    status = "PASSED" if passed else "FAILED"
    return {
        "validation_passed": passed,
        "validation_output": output,
        "current_agent": "validator",
        "messages": [
            AIMessage(content=f"[Validator] {status}: {output[:200]}")
        ],
    }
