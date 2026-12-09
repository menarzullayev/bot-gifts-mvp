"""/health, /ready and /metrics for the long-running moderation bot (0008.22), bound to 127.0.0.1.

/ready never calls Telegram: it reads the time of the last successful Telegram call, which a
background probe refreshes every PROBE_INTERVAL seconds.
"""

import asyncio
import json
import logging
import threading
import time
from collections.abc import Awaitable, Callable
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from prometheus_client import CONTENT_TYPE_LATEST, generate_latest

log = logging.getLogger(__name__)
TELEGRAM_STALE_AFTER = 300.0  # seconds
PROBE_INTERVAL = 60.0  # seconds
PROBE_CALL_TIMEOUT_S = 10.0  # a hung Telegram call is abandoned, the next probe still runs


class Readiness:
    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self.started = False
        self._telegram_ok_at: float | None = None

    def telegram_succeeded(self) -> None:
        self._telegram_ok_at = self._clock()

    def ready(self) -> bool:
        if not self.started or self._telegram_ok_at is None:
            return False
        return self._clock() - self._telegram_ok_at < TELEGRAM_STALE_AFTER


async def probe_telegram(
    readiness: Readiness, call: Callable[[], Awaitable[Any]], interval: float = PROBE_INTERVAL
) -> None:
    """Make one real Telegram call per interval; only a successful call counts as ready."""
    while True:
        try:
            async with asyncio.timeout(PROBE_CALL_TIMEOUT_S):
                await call()
        except Exception as e:
            log.warning("telegram probe failed: %s", type(e).__name__)
        else:
            readiness.telegram_succeeded()
        await asyncio.sleep(interval)


def make_handler(readiness: Readiness) -> type[BaseHTTPRequestHandler]:
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self) -> None:
            if self.path == "/health":
                self._send(200, json.dumps({"status": "ok"}).encode(), "application/json")
            elif self.path == "/ready":
                ok = readiness.ready()
                body = json.dumps({"ready": ok}).encode()
                self._send(200 if ok else 503, body, "application/json")
            elif self.path == "/metrics":
                self._send(200, generate_latest(), CONTENT_TYPE_LATEST)
            else:
                self._send(404, b"", "text/plain")

        def _send(self, status: int, body: bytes, content_type: str) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:  # noqa: A002 - base class name
            return  # access logs would duplicate the bot's own log lines

    return Handler


def serve(readiness: Readiness, port: int) -> ThreadingHTTPServer:
    server = ThreadingHTTPServer(("127.0.0.1", port), make_handler(readiness))
    threading.Thread(target=server.serve_forever, name="health", daemon=True).start()
    return server
