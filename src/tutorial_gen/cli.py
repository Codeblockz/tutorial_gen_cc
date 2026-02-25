"""CLI entry point for the tutorial generator."""

from __future__ import annotations

import asyncio
import sys
from pathlib import Path

import click
from dotenv import load_dotenv


@click.group()
def main() -> None:
    """tutgen — Claude Code tutorial generator."""
    load_dotenv()


@main.command()
@click.option("--dry-run", is_flag=True, help="Fetch + diff only, show what would be generated")
@click.option("--limit", type=int, default=0, help="Max features to process (0 = all)")
def run(dry_run: bool, limit: int) -> None:
    """Run the tutorial generation pipeline."""
    asyncio.run(_run_pipeline(dry_run=dry_run, limit=limit))


async def _run_pipeline(*, dry_run: bool, limit: int) -> None:
    """Execute the pipeline asynchronously."""
    from tutorial_gen.db import TutorialDB
    from tutorial_gen.graph import build_graph

    # Ensure DB is initialized
    db = TutorialDB()
    db.close()

    click.echo("Starting tutorial generation pipeline...")

    if dry_run:
        # Only run fetch + diff, no LLM calls
        from tutorial_gen.nodes.fetch import fetch_changelog
        from tutorial_gen.nodes.diff import diff_features

        click.echo("Fetching CHANGELOG.md...")
        fetch_result = await fetch_changelog({})
        click.echo(f"  Fetched {len(fetch_result['raw_changelog'])} chars")

        diff_result = diff_features({"raw_changelog": fetch_result["raw_changelog"]})
        features = diff_result["new_features"]

        if limit > 0:
            features = features[:limit]

        click.echo(f"\nFound {len(features)} new features:")
        for i, f in enumerate(features, 1):
            click.echo(f"  {i}. [{f.release_version}] {f.title}")

        return

    # Full pipeline
    from langgraph.checkpoint.sqlite.aio import AsyncSqliteSaver

    initial_state = {
        "messages": [],
        "raw_changelog": "",
        "new_features": [],
        "current_feature_index": 0,
        "research_context": "",
        "feature_type": "cli",
        "tutorial_markdown": "",
        "tutorial_script": "",
        "tutorial_script_filename": "",
        "validation_output": "",
        "validation_passed": False,
        "fix_attempts": 0,
        "supervisor_iterations": 0,
        "processed_features": [],
        "errors": [],
    }

    skip_fetch = False

    if limit > 0:
        from tutorial_gen.nodes.fetch import fetch_changelog
        from tutorial_gen.nodes.diff import diff_features

        click.echo("Fetching changelog and finding new features...")
        fetch_result = await fetch_changelog({})
        diff_result = diff_features({"raw_changelog": fetch_result["raw_changelog"]})
        all_features = diff_result["new_features"]
        features = all_features[:limit]
        click.echo(
            f"Processing {len(features)} of {len(all_features)} features..."
        )
        initial_state["raw_changelog"] = fetch_result["raw_changelog"]
        initial_state["new_features"] = features
        skip_fetch = True

    builder = build_graph(skip_fetch=skip_fetch)

    async with AsyncSqliteSaver.from_conn_string("tutorials/checkpoints.db") as checkpointer:
        compiled = builder.compile(checkpointer=checkpointer)

        config = {"configurable": {"thread_id": "tutgen-run"}}

        final_state = await compiled.ainvoke(initial_state, config)

        processed = final_state.get("processed_features", [])
        errors = final_state.get("errors", [])

        click.echo(f"\nDone! Processed {len(processed)} features.")
        if errors:
            click.echo(f"Errors: {len(errors)}")
            for err in errors:
                click.echo(f"  - {err}", err=True)


@main.command()
def status() -> None:
    """Show database statistics."""
    from tutorial_gen.db import TutorialDB

    db = TutorialDB()
    count = db.count_processed()
    last_sha = db.get_last_processed_sha()
    db.close()

    click.echo(f"Processed features: {count}")
    click.echo(f"Last changelog SHA: {last_sha or 'none'}")


@main.command(name="list")
def list_tutorials() -> None:
    """List all generated tutorials."""
    from tutorial_gen.db import TutorialDB

    db = TutorialDB()
    tutorials = db.get_all_processed()
    db.close()

    if not tutorials:
        click.echo("No tutorials generated yet.")
        return

    click.echo(f"Generated tutorials ({len(tutorials)}):\n")
    for t in tutorials:
        click.echo(f"  [{t['release_version']}] {t['title']}")
        click.echo(f"    Path: {t['tutorial_path']}")
        click.echo(f"    Processed: {t['processed_at']}")
        click.echo()
