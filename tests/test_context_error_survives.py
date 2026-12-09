"""The log context must survive an error: the framework logs it after the wrapper returned.

Decision 0008.76, the same rule as docs/standards/logging (Kurigram handlers and the WSGI dashboard).
"""

from collections.abc import Callable
from typing import Any

import pytest
import structlog

from gifts_mvp.shared.context_kurigram import log_context
from gifts_mvp.shared.context_wsgi import WSGIRequestLogContext


async def test_kurigram_error_keeps_the_handler_context() -> None:
    structlog.contextvars.clear_contextvars()

    @log_context
    async def fails(client: object, update: object) -> None:
        raise ValueError("boom")

    with pytest.raises(ValueError, match="boom"):
        await fails(None, None)
    assert "fails" in structlog.contextvars.get_contextvars()["handler"]
    structlog.contextvars.clear_contextvars()


def test_wsgi_error_keeps_the_request_context() -> None:
    structlog.contextvars.clear_contextvars()

    def app(environ: dict[str, Any], start_response: Any) -> list[bytes]:
        raise ValueError("boom")

    def start_response(status: str, headers: list[tuple[str, str]], exc_info: Any = None) -> Callable[[bytes], object]:
        return lambda _body: None

    environ = {"REQUEST_METHOD": "GET", "PATH_INFO": "/x", "HTTP_X_REQUEST_ID": "r1"}
    with pytest.raises(ValueError, match="boom"):
        WSGIRequestLogContext(app)(environ, start_response)
    assert structlog.contextvars.get_contextvars()["request_id"] == "r1"
    structlog.contextvars.clear_contextvars()
