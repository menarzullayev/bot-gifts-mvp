"""Cloud NSFW confirmation (Sightengine) over aiohttp: parsing, no-key skip and a retried 503."""

from pathlib import Path

import pytest
from aioresponses import aioresponses

from gifts_mvp.modules.moderation.infrastructure import detector

URL = "https://api.sightengine.com/1.0/check.json"


@pytest.fixture
def keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SIGHTENGINE_USER", "user")
    monkeypatch.setenv("SIGHTENGINE_SECRET", "secret")


@pytest.mark.asyncio
async def test_cloud_confirm_parses_the_scores(tmp_path: Path, keys: None) -> None:
    image = tmp_path / "a.jpg"
    image.write_bytes(b"not-a-real-image")
    with aioresponses() as mocked:
        mocked.post(
            URL,
            payload={"nudity": {"sexual_activity": 0.97}, "recreational_drug": {"prob": 0.1}},
        )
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
async def test_transient_503_is_retried_once(tmp_path: Path, keys: None) -> None:
    image = tmp_path / "a.jpg"
    image.write_bytes(b"x")
    with aioresponses() as mocked:
        mocked.post(URL, status=503)
        mocked.post(URL, payload={"nudity": {"sexual_activity": 0.1}})
        result = await detector.cloud_confirm_nsfw(str(image))
    assert result == {"nsfw": False, "drug": False, "sexual": 0.1, "drug_prob": 0}
