"""/health, /ready, /metrics on loopback and the Telegram probe (0008.22)."""

import asyncio
import json
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

import pytest

from gifts_mvp.shared import health


class FakeClock:
    def __init__(self) -> None:
        self.now = 1000.0

    def __call__(self) -> float:
        return self.now


@pytest.fixture
def served() -> Iterator[tuple[health.Readiness, int]]:
    readiness = health.Readiness()
    server = health.serve(readiness, 0)  # port 0: the OS picks a free loopback port
    try:
        yield readiness, int(server.server_address[1])
    finally:
        server.shutdown()
        server.server_close()


def get(port: int, path: str) -> tuple[int, bytes]:
    try:
        with urllib.request.urlopen(f"http://127.0.0.1:{port}{path}", timeout=5) as resp:
            return resp.status, resp.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


def test_not_ready_until_started_and_telegram_answered() -> None:
    readiness = health.Readiness(FakeClock())
    assert readiness.ready() is False
    readiness.started = True
    assert readiness.ready() is False  # no successful Telegram call yet
    readiness.telegram_succeeded()
    assert readiness.ready() is True


def test_ready_turns_false_once_telegram_is_stale() -> None:
    clock = FakeClock()
    readiness = health.Readiness(clock)
    readiness.started = True
    readiness.telegram_succeeded()
    clock.now += health.TELEGRAM_STALE_AFTER - 1
    assert readiness.ready() is True
    clock.now += 1
    assert readiness.ready() is False


def test_health_is_ok_even_when_not_ready(served: tuple[health.Readiness, int]) -> None:
    _, port = served
    status, body = get(port, "/health")
    assert status == 200
    assert json.loads(body) == {"status": "ok"}


def test_ready_is_503_then_200(served: tuple[health.Readiness, int]) -> None:
    readiness, port = served
    status, body = get(port, "/ready")
    assert status == 503
    assert json.loads(body) == {"ready": False}
    readiness.started = True
    readiness.telegram_succeeded()
    status, body = get(port, "/ready")
    assert status == 200
    assert json.loads(body) == {"ready": True}


def test_metrics_is_prometheus_text(served: tuple[health.Readiness, int]) -> None:
    _, port = served
    status, body = get(port, "/metrics")
    assert status == 200
    assert b"# HELP" in body


def test_unknown_path_is_404(served: tuple[health.Readiness, int]) -> None:
    _, port = served
    status, _ = get(port, "/admin")
    assert status == 404


def test_probe_counts_only_successful_calls(monkeypatch: pytest.MonkeyPatch) -> None:
    readiness = health.Readiness()
    readiness.started = True

    async def stop_after_one_round(_: float) -> None:
        raise asyncio.CancelledError

    async def failing_call() -> Any:
        raise OSError("network down")

    async def working_call() -> Any:
        return True

    monkeypatch.setattr(asyncio, "sleep", stop_after_one_round)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(health.probe_telegram(readiness, failing_call))
    assert readiness.ready() is False

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(health.probe_telegram(readiness, working_call))
    assert readiness.ready() is True
