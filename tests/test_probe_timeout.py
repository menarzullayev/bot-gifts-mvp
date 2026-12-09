"""A hung Telegram probe call is abandoned after its timeout, so the probe loop keeps going."""

import asyncio

import pytest

from gifts_mvp.shared import health


async def test_a_hung_probe_call_is_abandoned_and_the_loop_continues(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(health, "PROBE_CALL_TIMEOUT_S", 0.02)
    calls: list[int] = []

    async def hung() -> None:
        calls.append(1)
        await asyncio.sleep(3600)

    readiness = health.Readiness()
    task = asyncio.create_task(health.probe_telegram(readiness, hung, interval=0.001))
    await asyncio.sleep(0.2)
    task.cancel()

    assert len(calls) >= 3
    assert not readiness.ready()
