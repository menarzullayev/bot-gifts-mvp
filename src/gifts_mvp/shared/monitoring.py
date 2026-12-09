"""Healthchecks heartbeat and Sentry errors for the long-running tools (0008.11, 0008.15).

Both are off unless their variable is set. The ping key stays in the URL only; tokens and personal
data are removed before any error leaves the process.
"""

from __future__ import annotations

import asyncio
import json
import logging
import re
import urllib.request
from collections.abc import Callable, Mapping
from typing import Any, cast

import sentry_sdk
from sentry_sdk.integrations.logging import LoggingIntegration
from sentry_sdk.types import Event, Hint

log = logging.getLogger(__name__)
INTERVAL = 60.0  # seconds between pings
TOKEN_RE = re.compile(r"\d{6,}:[A-Za-z0-9_-]{30,}")
PERSONAL_KEYS = ("user", "request", "breadcrumbs")


def check_url(key: str, process: str) -> str:
    return f"https://hc-ping.com/{key}/bot-gifts-mvp-{process}"


def ping_url(base: str, suffix: str) -> str:
    # ?create=1 comes last: /start and /fail are path suffixes.
    return f"{base}{suffix}?create=1"


def send(url: str) -> None:
    try:
        urllib.request.urlopen(url, timeout=10)  # noqa: S310 - fixed Healthchecks URL
    except OSError as e:
        log.warning("heartbeat ping failed: %s", type(e).__name__)


async def heartbeat(key: str | None, process: str, is_healthy: Callable[[], bool]) -> None:
    """Ping /start, then every INTERVAL: plain when healthy, /fail when not, until cancelled.

    The loop always runs; without a key it evaluates readiness and sends nothing (0008.11c).
    """
    base = check_url(key, process) if key else ""
    if key:
        await asyncio.to_thread(send, ping_url(base, "/start"))
    while True:
        await asyncio.sleep(INTERVAL)
        healthy = is_healthy()
        if key:
            await asyncio.to_thread(send, ping_url(base, "" if healthy else "/fail"))


def scrub(event: Event, hint: Hint) -> Event | None:
    data: dict[str, Any] = dict(event)
    for key in PERSONAL_KEYS:
        data.pop(key, None)
    entry = data.get("logentry")
    if isinstance(entry, dict):  # log arguments can hold user ids; the template stays
        data["logentry"] = {k: v for k, v in entry.items() if k != "params"}
    cleaned = TOKEN_RE.sub("<redacted>", json.dumps(data, ensure_ascii=False, default=str))
    return cast(Event, json.loads(cleaned))


def init_sentry(env: Mapping[str, str]) -> bool:
    dsn = env.get("SENTRY_DSN")
    if not dsn:
        return False
    sentry_sdk.init(
        dsn=dsn,
        before_send=scrub,
        # No frame variables, cookies, URL params, request bodies or queues (template guard).
        data_collection={
            "user_info": False,
            "stack_frame_variables": False,
            "http_bodies": [],
            "cookies": {"mode": "off"},
            "url_query_params": {"mode": "off"},
            "database_query_data": False,
            "queues": False,
        },
        max_breadcrumbs=0,
        auto_enabling_integrations=False,
        # Handlers catch and log their errors: this is what sends them (level=None: no breadcrumbs).
        integrations=[LoggingIntegration(level=None, event_level=logging.ERROR)],
        traces_sample_rate=0.0,
    )
    return True


def heartbeat_key(env: Mapping[str, str]) -> str | None:
    return env.get("HC_PING_KEY") or None
