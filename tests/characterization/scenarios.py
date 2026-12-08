"""Characterization of gifts-mvp (0008.17): pure helpers and file scans, with fakes.

The scripts import `config` (untracked, holds secrets locally) and `pyrogram` at import time. Both
are replaced here by in-memory fakes, so nothing secret is read and no network is used.
"""

from __future__ import annotations

import importlib
import os
import sys
import tempfile
import types
from datetime import UTC, datetime
from pathlib import Path
from types import SimpleNamespace
from typing import Any

ROOT = Path(__file__).resolve().parents[2]


def _install_fakes() -> None:
    os.environ.setdefault("TG_API_ID", "1")
    os.environ.setdefault("TG_API_HASH", "fake")
    os.environ.setdefault("GIFTS_WORKDIR", str(ROOT))
    if "pyrogram" not in sys.modules:
        pg = types.ModuleType("pyrogram")
        pg.Client = object  # type: ignore[attr-defined]  # test stub: replaces an untyped pyrogram module attribute
        pg.raw = SimpleNamespace()  # type: ignore[attr-defined]  # test stub: replaces an untyped pyrogram module attribute
        pg.types = SimpleNamespace()  # type: ignore[attr-defined]  # test stub: replaces an untyped pyrogram module attribute
        pg.filters = SimpleNamespace()  # type: ignore[attr-defined]  # test stub: replaces an untyped pyrogram module attribute
        pg.idle = lambda: None  # type: ignore[attr-defined]  # test stub: replaces an untyped pyrogram module attribute
        sys.modules["pyrogram"] = pg


def _load(name: str) -> Any:
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    _install_fakes()
    return importlib.import_module(name)


TEXTS = [None, "", "hello world", "Bu yerda Kokain bor", "heroin and weed", "Qamoq ishi"]
TS_INPUTS: list[Any] = [
    None,
    datetime(2026, 1, 2, 3, 4, 5, tzinfo=UTC),
    1_700_000_000,
    "not-a-number",
]


def _fake_raw(alt: str | None, set_id: int | None) -> Any:
    attrs = [SimpleNamespace(alt=alt, stickerset=SimpleNamespace(id=set_id) if set_id else None)]
    return SimpleNamespace(sticker=SimpleNamespace(attributes=attrs))


def capture(tmp: Path) -> dict[str, Any]:
    analyze = _load("gifts_mvp.modules.gifts.application.analyze_gifts")
    detector = _load("gifts_mvp.modules.moderation.infrastructure.detector")
    scan = _load("gifts_mvp.modules.moderation.application.mod_scan_all")

    folder = tmp / "media"
    folder.mkdir(parents=True, exist_ok=True)
    for name in ["a.jpg", "b.MP4", "c.txt", "d.png"]:
        (folder / name).write_bytes(b"x")

    def fake_image(path: str, threshold: float = 0.55) -> dict[str, Any]:
        return {
            "raw_score": 0.6 if path.endswith("a.jpg") else 0.0,
            "labels": ["EXPOSED"] if path.endswith("a.jpg") else [],
            "w": 10,
            "h": 20,
            "dets": [],
        }

    def fake_video(path: str, **_: Any) -> dict[str, Any]:
        return {"raw_score": 0.2, "labels": [], "w": 4, "h": 4, "dets": []}

    original = (scan.det.image_full, scan.det.nsfw_video)
    scan.det.image_full, scan.det.nsfw_video = fake_image, fake_video
    try:
        items = scan.scan_folder(str(folder))
        counted = scan.count_files(str(folder))
    finally:
        scan.det.image_full, scan.det.nsfw_video = original

    return {
        "ts": [analyze.ts(v) for v in TS_INPUTS],
        "emoji_and_set": [
            list(analyze.emoji_and_set(_fake_raw("🧸", 42))),
            list(analyze.emoji_and_set(_fake_raw(None, None))),
            list(analyze.emoji_and_set(SimpleNamespace(sticker=None))),
        ],
        "drugs_text": [detector.drugs_text(t) for t in TEXTS],
        "scan_folder": items,
        "count_files": counted,
        "thresholds": [detector.NSFW_THRESHOLD, detector.SUSPICIOUS_BAND],
    }


def run_with_tmp() -> dict[str, Any]:
    with tempfile.TemporaryDirectory() as tmp:
        return capture(Path(tmp))
