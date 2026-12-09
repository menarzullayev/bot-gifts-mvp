"""Fluent messages: shared/locales/<lang>/<bundle>.ftl, with en as the fallback for missing keys."""

from pathlib import Path

from fluent.runtime import FluentLocalization, FluentResourceLoader, resolver

# fluent.runtime 0.4.0 renders arguments over 1000 characters as an error: lift the limit (0007.16).
resolver.MAX_PART_LENGTH = 1_000_000

LOCALES = Path(__file__).resolve().parent / "locales"
FALLBACK = "en"


class Translator:
    def __init__(self, lang: str, bundle: str) -> None:
        if not (LOCALES / lang).is_dir():
            raise ValueError(f"unsupported language: {lang}")
        languages = [lang] if lang == FALLBACK else [lang, FALLBACK]
        loader = FluentResourceLoader(str(LOCALES / "{locale}"))
        # Values are inserted as they are: no Unicode isolation marks in Telegram text.
        self._messages = FluentLocalization(
            languages, [f"{bundle}.ftl"], loader, use_isolating=False
        )

    def __call__(self, key: str, **args: str) -> str:
        return str(self._messages.format_value(key, args))
