"""The heartbeat loop runs without a ping key (decision 0008.11c); the key only decides the pings."""

import asyncio

import pytest

from gifts_mvp.shared import monitoring


async def test_without_a_key_the_loop_keeps_checking_and_sends_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    sent: list[str] = []
    checks: list[int] = []

    def is_healthy() -> bool:
        checks.append(1)
        return True

    monkeypatch.setattr(monitoring, "INTERVAL", 0.001)
    monkeypatch.setattr(monitoring, "send", sent.append)

    task = asyncio.create_task(monitoring.heartbeat(None, "mod-bot", is_healthy))
    await asyncio.sleep(0.05)
    task.cancel()

    assert len(checks) >= 2
    assert sent == []
