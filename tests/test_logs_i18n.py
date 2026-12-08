"""JSON logging and Fluent messages for the moderation bot."""

import json
import logging
import re

import pytest

from gifts_mvp.shared import logs
from gifts_mvp.shared.i18n import LOCALES, Translator


def message_keys(lang: str) -> set[str]:
    text = (LOCALES / lang / "mod_bot.ftl").read_text(encoding="utf-8")
    return set(re.findall(r"^([a-z][a-z0-9-]*) =", text, flags=re.MULTILINE))


def test_structlog_and_stdlib_lines_are_json(capsys: pytest.CaptureFixture[str]) -> None:
    root = logging.getLogger()
    saved_handlers, saved_level = root.handlers[:], root.level
    try:
        logs.configure_logging()
        logging.getLogger("mod_bot").info("hello")
        line = capsys.readouterr().out.strip().splitlines()[-1]
    finally:
        root.handlers, root.level = saved_handlers, saved_level
    record = json.loads(line)
    assert record["event"] == "hello"
    assert record["level"] == "info"
    assert record["logger"] == "mod_bot"


def test_uzbek_is_the_default_language_and_renders_variables() -> None:
    t = Translator("uz", "mod_bot")
    assert t("action-failed", error="X") == "→ ❌ harakat xatosi: X"
    assert t("cloud-none") == "cloud yo'q"


def test_english_renders_variables() -> None:
    t = Translator("en", "mod_bot")
    assert t("action-failed", error="X") == "→ ❌ action failed: X"


def test_both_locales_define_the_same_keys() -> None:
    uz, en = message_keys("uz"), message_keys("en")
    assert uz
    assert uz == en


def test_unsupported_language_is_rejected() -> None:
    with pytest.raises(ValueError, match="unsupported language"):
        Translator("ru", "mod_bot")
