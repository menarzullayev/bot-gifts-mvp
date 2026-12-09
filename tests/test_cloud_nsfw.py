"""Cloud NSFW confirmation (Sightengine) over aiohttp: scores, no-key skip and a retried 503.

A local aiohttp TestServer stands in for the API (aioresponses 0.7.9 breaks with aiohttp 3.14).
"""

from collections.abc import AsyncIterator
from pathlib import Path
from typing import Any

import pytest
import pytest_asyncio
from aiohttp import web
from aiohttp.test_utils import TestServer

from gifts_mvp.modules.moderation.infrastructure import detector


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGHTENGINE_USER", "user")
    monkeypatch.setenv("SIGHTENGINE_SECRET", "secret")


@pytest_asyncio.fixture
async def api(monkeypatch: pytest.MonkeyPatch) -> AsyncIterator[dict[str, Any]]:
    state: dict[str, Any] = {"responses": []}

    async def check(_request: web.Request) -> web.Response:
        response: web.Response = state["responses"].pop(0)
        return response

    app = web.Application()
    app.router.add_post("/check.json", check)
    server = TestServer(app)
    await server.start_server()
    monkeypatch.setattr(detector, "SIGHTENGINE_URL", str(server.make_url("/check.json")))
    try:
        yield state
    finally:
        await server.close()


@pytest.mark.asyncio
async def test_cloud_confirm_parses_the_scores(
    tmp_path: Path, keys: None, api: dict[str, Any]
) -> None:
    image = tmp_path / "a.jpg"
    image.write_bytes(b"not-a-real-image")
    api["responses"] = [
        web.json_response({"nudity": {"sexual_activity": 0.97}, "recreational_drug": {"prob": 0.1}})
    ]
    result = await detector.cloud_confirm_nsfw(str(image))
    assert result == {"nsfw": True, "drug": False, "sexual": 0.97, "drug_prob": 0.1}


@pytest.mark.asyncio
async def test_cloud_confirm_is_skipped_without_keys(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.delenv("SIGHTENGINE_USER", raising=False)
    monkeypatch.delenv("SIGHTENGINE_SECRET", raising=False)
    assert await detector.cloud_confirm_nsfw(str(tmp_path / "a.jpg")) is None


@pytest.mark.asyncio
async def test_transient_503_is_retried_once(
    tmp_path: Path, keys: None, api: dict[str, Any]
) -> None:
    image = tmp_path / "a.jpg"
    image.write_bytes(b"x")
    api["responses"] = [
        web.Response(status=503),
        web.json_response({"nudity": {"sexual_activity": 0.1}}),
    ]
    result = await detector.cloud_confirm_nsfw(str(image))
    assert result == {"nsfw": False, "drug": False, "sexual": 0.1, "drug_prob": 0}
    assert api["responses"] == []
