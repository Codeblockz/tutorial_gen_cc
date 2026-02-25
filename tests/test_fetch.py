"""Tests for the changelog fetching node."""

from __future__ import annotations

import httpx
import pytest
import respx

from tutorial_gen.nodes.fetch import CHANGELOG_URL, fetch_changelog


@pytest.mark.asyncio
async def test_fetch_changelog_success():
    """Test successful changelog fetch."""
    fake_content = "# Changelog\n\n## 1.0.0\n\n- Initial release\n"

    with respx.mock:
        respx.get(CHANGELOG_URL).mock(
            return_value=httpx.Response(200, text=fake_content)
        )
        result = await fetch_changelog({})

    assert result["raw_changelog"] == fake_content
    assert len(result["messages"]) == 1


@pytest.mark.asyncio
async def test_fetch_changelog_http_error():
    """Test that HTTP errors are raised."""
    with respx.mock:
        respx.get(CHANGELOG_URL).mock(
            return_value=httpx.Response(404)
        )
        with pytest.raises(httpx.HTTPStatusError):
            await fetch_changelog({})
