"""Emoji-pack tools with a fake Telegram client: no network, no real account."""

from types import SimpleNamespace
from typing import Any, ClassVar

import pytest
from pyrogram.raw.functions.messages.upload_media import UploadMedia
from pyrogram.raw.functions.stickers.create_sticker_set import CreateStickerSet

from gifts_mvp.modules.emoji.application import analyze_emoji_pack, create_emoji_set


class FakeClient:
    instances: ClassVar[list[FakeClient]] = []

    def __init__(self, *_: Any, **__: Any) -> None:
        self.requests: list[Any] = []
        self.stopped = False
        self.fail_create = False
        FakeClient.instances.append(self)

    async def start(self) -> None:
        return None

    async def stop(self) -> None:
        self.stopped = True

    async def get_me(self) -> Any:
        return SimpleNamespace(username="tester", is_premium=True)

    async def save_file(self, path: str) -> str:
        return f"uploaded:{path}"

    async def invoke(self, request: Any) -> Any:
        self.requests.append(request)
        if isinstance(request, UploadMedia):
            doc = SimpleNamespace(id=5, access_hash=6, file_reference=b"ref")
            return SimpleNamespace(document=doc)
        if isinstance(request, CreateStickerSet):
            if self.fail_create:
                raise RuntimeError("FLOOD_WAIT")
            return SimpleNamespace(
                set=SimpleNamespace(short_name="pack", title="T", count=len(request.stickers))
            )
        raise AssertionError(f"unexpected request {type(request).__name__}")


@pytest.fixture(autouse=True)
def fake_client(monkeypatch: pytest.MonkeyPatch, tmp_path: Any) -> None:
    FakeClient.instances.clear()
    monkeypatch.setattr(create_emoji_set, "Client", FakeClient)
    monkeypatch.setattr(create_emoji_set, "OUT_DIR", str(tmp_path / "out"))
    monkeypatch.setattr(create_emoji_set, "make_text_tgs", lambda name, path: 42)


def test_analyze_module_imports_the_raw_classes() -> None:
    assert callable(analyze_emoji_pack.main)


async def test_upload_tgs_returns_an_input_document() -> None:
    app = FakeClient()
    doc = await create_emoji_set.upload_tgs(app, "/x/ALI.tgs")
    assert (doc.id, doc.access_hash, doc.file_reference) == (5, 6, b"ref")
    upload = app.requests[0]
    assert upload.media.file == "uploaded:/x/ALI.tgs"
    assert upload.media.attributes[0].file_name == "ALI.tgs"


async def test_main_uploads_each_name_and_creates_the_set(
    capsys: pytest.CaptureFixture[str],
) -> None:
    await create_emoji_set.main("pack", "Title", ["ALI", "NODIRA"])
    app = FakeClient.instances[-1]
    create = [r for r in app.requests if isinstance(r, CreateStickerSet)]
    assert len(create) == 1
    assert len(create[0].stickers) == 2
    assert create[0].emojis is True
    assert app.stopped is True
    assert "TO'PLAM YARATILDI" in capsys.readouterr().out


async def test_main_reports_a_failed_create_and_still_stops(
    capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    original_init = FakeClient.__init__

    def failing_init(self: FakeClient, *a: Any, **k: Any) -> None:
        original_init(self, *a, **k)
        self.fail_create = True

    monkeypatch.setattr(FakeClient, "__init__", failing_init)
    await create_emoji_set.main("pack", "Title", ["ALI"])
    app = FakeClient.instances[-1]
    assert app.stopped is True
    assert "XATO: RuntimeError - FLOOD_WAIT" in capsys.readouterr().out
