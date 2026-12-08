"""Heartbeat and Sentry: off unless configured; pings end with ?create=1; events are scrubbed."""

import asyncio
import logging
import urllib.request
from typing import Any, cast

import pytest
import sentry_sdk
from sentry_sdk.types import Event

from gifts_mvp.shared import monitoring

KEY = "abc123"
BASE = f"https://hc-ping.com/{KEY}/bot-gifts-mvp-mod-bot"
SAMPLE = "123456789:" + "AAHdqTcvCH1vGWJxfSeofSAs0K5PALDsaw"


@pytest.mark.parametrize("suffix", ["", "/start", "/fail"])
def test_every_ping_carries_slug_and_create_last(suffix: str) -> None:
    assert monitoring.ping_url(BASE, suffix) == f"{BASE}{suffix}?create=1"


def test_check_url_uses_repo_and_process_slug() -> None:
    assert monitoring.check_url(KEY, "mod-bot") == BASE


def test_heartbeat_sends_start_then_waits_when_healthy(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []

    async def fake_sleep(_: float) -> None:
        raise asyncio.CancelledError

    monkeypatch.setattr(monitoring, "send", sent.append)
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)

    async def run() -> None:
        await monitoring.heartbeat(KEY, "mod-bot", lambda: True)

    with pytest.raises(asyncio.CancelledError):
        asyncio.run(run())
    assert sent == [f"{BASE}/start?create=1"]


def test_sentry_is_off_without_dsn(monkeypatch: pytest.MonkeyPatch) -> None:
    called: list[str] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: called.append("init"))
    assert monitoring.init_sentry({}) is False
    assert called == []


def test_scrub_removes_personal_keys_and_redacts_tokens() -> None:
    event = {"message": f"token {SAMPLE}", "user": {"id": 1}, "request": {}, "breadcrumbs": []}
    out = monitoring.scrub(cast(Event, event), {})
    assert out is not None
    assert "user" not in out
    assert SAMPLE not in str(out)
    assert out["message"] == "token <redacted>"


def test_scrub_drops_log_arguments_that_can_hold_user_ids() -> None:
    event = {"logentry": {"message": "user %s banned", "params": [42]}}
    out = monitoring.scrub(cast(Event, event), {})
    assert out is not None
    assert out["logentry"] == {"message": "user %s banned"}


def test_heartbeat_key_is_optional() -> None:
    assert monitoring.heartbeat_key({}) is None
    assert monitoring.heartbeat_key({"HC_PING_KEY": KEY}) == KEY
    assert cast(Any, monitoring.heartbeat_key({"HC_PING_KEY": ""})) is None


def test_send_logs_a_failed_ping_and_does_not_raise(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def boom(*_: Any, **__: Any) -> None:
        raise OSError("no route")

    monkeypatch.setattr(urllib.request, "urlopen", boom)
    with caplog.at_level(logging.WARNING):
        monitoring.send(BASE)
    assert "heartbeat ping failed: OSError" in caplog.text


def test_sentry_init_with_dsn_registers_scrub(monkeypatch: pytest.MonkeyPatch) -> None:
    seen: dict[str, Any] = {}
    monkeypatch.setattr(sentry_sdk, "init", lambda **kw: seen.update(kw))
    assert monitoring.init_sentry({"SENTRY_DSN": "https://k@o.ingest.sentry.io/1"}) is True
    assert seen["before_send"] is monitoring.scrub


def test_heartbeat_reports_fail_when_unhealthy(monkeypatch: pytest.MonkeyPatch) -> None:
    sent: list[str] = []
    ticks = iter([None])  # one loop iteration, then cancel

    async def fake_sleep(_: float) -> None:
        if next(ticks, "stop") is None:
            return
        raise asyncio.CancelledError

    monkeypatch.setattr(monitoring, "send", sent.append)
    monkeypatch.setattr(asyncio, "sleep", fake_sleep)
    with pytest.raises(asyncio.CancelledError):
        asyncio.run(monitoring.heartbeat(KEY, "mod-bot", lambda: False))
    assert sent == [f"{BASE}/start?create=1", f"{BASE}/fail?create=1"]
