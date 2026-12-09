"""Moderation decisions: dry-run by default, admins protected, Fluent messages (0008.22)."""

import asyncio
import time
from collections.abc import Iterator
from types import SimpleNamespace
from typing import Any

import pytest

from gifts_mvp.modules.moderation.application import mod_bot
from gifts_mvp.modules.moderation.infrastructure import detector


class FakeApp:
    def __init__(self) -> None:
        self.sent: list[str] = []
        self.banned: list[tuple[int, int]] = []
        self.fail_ban = False

    async def send_message(self, chat: str, text: str) -> None:
        assert chat == "me"
        self.sent.append(text)

    async def ban_chat_member(self, chat_id: int, user_id: int) -> None:
        if self.fail_ban:
            raise RuntimeError("no rights")
        self.banned.append((chat_id, user_id))


class FakeMessage:
    def __init__(self, user_id: int = 7, text: str = "", photo: bool = False) -> None:
        self.from_user = SimpleNamespace(id=user_id, username="someone")
        self.chat = SimpleNamespace(id=-100)
        self.text = text
        self.caption = None
        self.photo = photo
        self.video = None
        self.animation = None
        self.video_note = None
        self.document = None
        self.deleted = False

    async def delete(self) -> None:
        self.deleted = True

    async def download(self, file_name: str) -> str:
        return file_name


@pytest.fixture(autouse=True)
def clean_state() -> Iterator[None]:
    mod_bot.admins.clear()
    mod_bot.joins.clear()
    yield
    mod_bot.admins.clear()
    mod_bot.joins.clear()


def test_dry_run_only_logs() -> None:
    app, msg = FakeApp(), FakeMessage()
    asyncio.run(mod_bot.enforce(app, msg, "NSFW(18+)", "labels=[] score=0.9"))
    assert msg.deleted is False
    assert app.banned == []
    assert "🟡[DRY]" in app.sent[-1]
    assert "dry-run: harakat qilinmadi" in app.sent[-1]


def test_admin_is_never_acted_on(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod_bot, "DRY_RUN", False)
    mod_bot.admins.add(7)
    app, msg = FakeApp(), FakeMessage(user_id=7)
    asyncio.run(mod_bot.enforce(app, msg, "NARKOTIK(matn)", "words=[]"))
    assert msg.deleted is False
    assert app.banned == []
    assert "admin himoyada" in app.sent[-1]


def test_enforce_deletes_and_bans_when_enabled(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod_bot, "DRY_RUN", False)
    app, msg = FakeApp(), FakeMessage(user_id=9)
    asyncio.run(mod_bot.enforce(app, msg, "NSFW(18+)", "labels=[]"))
    assert msg.deleted is True
    assert app.banned == [(-100, 9)]
    assert "xabar o'chirildi" in app.sent[-1]


def test_enforce_reports_a_failed_ban(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(mod_bot, "DRY_RUN", False)
    app, msg = FakeApp(), FakeMessage(user_id=9)
    app.fail_ban = True
    asyncio.run(mod_bot.enforce(app, msg, "NSFW(18+)", "labels=[]"))
    assert app.banned == []
    assert "harakat xatosi: RuntimeError: no rights" in app.sent[-1]


def test_new_member_is_flagged() -> None:
    mod_bot.joins[7] = time.time()
    app, msg = FakeApp(), FakeMessage(user_id=7)
    asyncio.run(mod_bot.enforce(app, msg, "NARKOTIK(matn)", "words=[]"))
    assert "yangi-a'zo" in app.sent[-1]


def test_on_member_records_join_time() -> None:
    update = SimpleNamespace(new_chat_member=SimpleNamespace(user=SimpleNamespace(id=5)))
    asyncio.run(mod_bot.on_member(FakeApp(), update))
    assert 5 in mod_bot.joins


def test_drug_text_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(detector, "drugs_text", lambda _: {"drugs": True, "matches": ["spice"]})
    app = FakeApp()
    asyncio.run(mod_bot.on_message(app, FakeMessage(text="spice")))
    assert "NARKOTIK(matn)" in app.sent[-1]
    assert "so'zlar=['spice']" in app.sent[-1]


def test_photo_nsfw_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        detector,
        "nsfw_image",
        lambda _: {"nsfw": True, "labels": ["EXPOSED"], "score": 0.9},
    )
    app = FakeApp()
    asyncio.run(mod_bot.on_message(app, FakeMessage(photo=True)))
    assert "NSFW(18+)" in app.sent[-1]
    assert "labels=['EXPOSED'] score=0.9" in app.sent[-1]


def _cloud(value):
    async def confirm(_path):
        return value

    return confirm


def test_suspicious_photo_without_cloud_confirmation_is_only_logged(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(
        detector,
        "nsfw_image",
        lambda _: {"nsfw": False, "suspicious": True, "susp_labels": ["X"]},
    )
    monkeypatch.setattr(detector, "cloud_confirm_nsfw", _cloud(None))
    app = FakeApp()
    asyncio.run(mod_bot.on_message(app, FakeMessage(photo=True)))
    assert "tasdiqlanmadi" in app.sent[-1]
    assert "cloud yo'q" in app.sent[-1]


def test_cloud_clean_suspicious_photo_is_not_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        detector,
        "nsfw_image",
        lambda _: {"nsfw": False, "suspicious": True, "susp_labels": ["X"]},
    )
    monkeypatch.setattr(detector, "cloud_confirm_nsfw", _cloud({"nsfw": False}))
    monkeypatch.setattr(mod_bot, "DRY_RUN", False)
    app, msg = FakeApp(), FakeMessage(photo=True)
    asyncio.run(mod_bot.on_message(app, msg))
    assert msg.deleted is False
    assert "cloud toza" in app.sent[-1]


def test_cloud_confirmed_nsfw_is_enforced(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(
        detector,
        "nsfw_image",
        lambda _: {"nsfw": False, "suspicious": True, "susp_labels": ["X"]},
    )
    monkeypatch.setattr(detector, "cloud_confirm_nsfw", _cloud({"nsfw": True, "sexual": 0.97}))
    app = FakeApp()
    asyncio.run(mod_bot.on_message(app, FakeMessage(photo=True)))
    assert "NSFW(cloud)" in app.sent[-1]
    assert "sexual=0.97" in app.sent[-1]


def test_plain_text_is_ignored(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(detector, "drugs_text", lambda _: {"drugs": False, "matches": []})
    app = FakeApp()
    asyncio.run(mod_bot.on_message(app, FakeMessage(text="hello")))
    assert app.sent == []


def test_handler_errors_are_logged_not_raised(
    monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    def boom(_: Any) -> None:
        raise RuntimeError("boom")

    monkeypatch.setattr(detector, "drugs_text", boom)
    asyncio.run(mod_bot.on_message(FakeApp(), FakeMessage(text="x")))
    assert "on_message xato: RuntimeError: boom" in caplog.text
