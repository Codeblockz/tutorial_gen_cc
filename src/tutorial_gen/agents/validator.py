"""Script Validator subagent: executes demo scripts and checks for errors."""

from __future__ import annotations

import asyncio
import os
import tempfile
from pathlib import Path

from langchain_core.messages import AIMessage

from tutorial_gen.state import PipelineState

SCRIPT_TIMEOUT = 60  # seconds


async def validator_node(state: PipelineState) -> dict:
    """Execute the generated script and validate it runs successfully."""
    script = state.get("tutorial_script", "")
    filename = state.get("tutorial_script_filename", "demo.sh")

    if not script:
        return {
            "validation_passed": False,
            "validation_output": "No script to validate",
            "current_agent": "validator",
            "messages": [AIMessage(content="[Validator] No script to validate")],
        }

    # Write script to temp file
    suffix = Path(filename).suffix or ".sh"
    with tempfile.NamedTemporaryFile(
        mode="w", suffix=suffix, delete=False, dir="/tmp"
    ) as f:
        f.write(script)
        script_path = f.name

    Path(script_path).chmod(0o755)

    # Execute the script
    try:
        if suffix == ".sh":
            cmd = ["bash", script_path]
        elif suffix == ".py":
            cmd = ["python3", script_path]
        else:
            cmd = ["bash", script_path]

        sanitized_env = {
            k: v for k, v in os.environ.items()
            if k not in {"ANTHROPIC_API_KEY", "GITHUB_TOKEN", "LANGSMITH_API_KEY"}
        }

        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            env=sanitized_env,
        )
        stdout, stderr = await asyncio.wait_for(
            proc.communicate(), timeout=SCRIPT_TIMEOUT
        )

        stdout_str = stdout.decode(errors="replace")
        stderr_str = stderr.decode(errors="replace")
        passed = proc.returncode == 0

        output_parts = []
        if stdout_str:
            output_parts.append(f"STDOUT:\n{stdout_str}")
        if stderr_str:
            output_parts.append(f"STDERR:\n{stderr_str}")
        output_parts.append(f"EXIT CODE: {proc.returncode}")
        output = "\n".join(output_parts)

    except asyncio.TimeoutError:
        passed = False
        output = f"Script timed out after {SCRIPT_TIMEOUT}s"
    except Exception as e:
        passed = False
        output = f"Execution error: {e}"
    finally:
        Path(script_path).unlink(missing_ok=True)

    status = "PASSED" if passed else "FAILED"
    return {
        "validation_passed": passed,
        "validation_output": output,
        "current_agent": "validator",
        "messages": [
            AIMessage(content=f"[Validator] {status}: {output[:200]}")
        ],
    }
