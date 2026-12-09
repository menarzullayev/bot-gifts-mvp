"""
@uzdevcommunity uchun moderatsiya userbot (tinglovchi).
Akkaunt: gift_research sessiya (@narzullayevs, guruh admini).

Oqim: har xabar -> aniqlash (NSFW rasm/video, narkotik matn) -> qaror -> harakat.
XAVFSIZLIK:
  DRY_RUN=True  -> faqat LOG (o'chirish/ban YO'Q). Aniqlik sozlangach False qiling.
  Adminlar (siz) hech qachon ban qilinmaydi (whitelist).

Ishlatish:
    ./venv/bin/python mod_bot.py --check     # ulanish + guruh + adminlarni tekshirish
    (chiqib ketadi)
    ./venv/bin/python mod_bot.py             # jonli tinglash (DRY_RUN)
Monitoring (0008.22): http://127.0.0.1:$MOD_BOT_HTTP_PORT/health, /ready, /metrics.
"""

import asyncio
import logging
import os
import secrets
import shutil
import sys
import tempfile
import time
from typing import Any

from pyrogram import Client, filters, idle
from pyrogram.enums import ChatMembersFilter
from pyrogram.handlers import ChatMemberUpdatedHandler, MessageHandler
from pyrogram.raw.functions.ping import Ping

from gifts_mvp.modules.moderation.infrastructure import detector as det
from gifts_mvp.shared import health, logs, monitoring
from gifts_mvp.shared.context_kurigram import log_context
from gifts_mvp.shared.i18n import Translator
from gifts_mvp.shared.settings import API_HASH, API_ID, MOD_BOT_HTTP_PORT, MOD_BOT_LANG, WORKDIR

# ================= SOZLAMALAR =================
SESSION = "gift_research"  # @narzullayevs (guruh admini)
TARGET = "uzdevcommunity"  # @uzdevcommunity
DRY_RUN = True  # True = faqat log; False = o'chirish+ban
LOG_TO_SAVED = True  # log'ni Saved Messages'ga ham yuborish
FLOOD_WINDOW = 600  # yangi a'zo oynasi (sekund)
# ==============================================

T = Translator(MOD_BOT_LANG, "mod_bot")
logger = logging.getLogger("mod_bot")
admins: set[int] = set()
joins: dict[int, float] = {}  # user_id -> join timestamp


async def log(app: Any, text: str) -> None:
    logger.info(text)
    if LOG_TO_SAVED:
        try:  # noqa: SIM105 - best-effort step: the error is ignored on purpose
            await app.send_message("me", text)
        except Exception:  # noqa: S110 - best-effort step: the error is ignored on purpose
            pass


async def enforce(app: Any, message: Any, reason: str, detail: str) -> None:
    u = message.from_user
    uid = u.id if u else None
    uname = ("@" + u.username) if (u and u.username) else T("user-id", id=str(uid))
    is_new = uid in joins and time.time() - joins[uid] < FLOOD_WINDOW
    head = T(
        "verdict",
        tag=T("tag-dry-run") if DRY_RUN else T("tag-enforce"),
        reason=reason,
        new=(" " + T("new-member")) if is_new else "",
        user=uname,
        detail=detail,
    )
    if uid in admins:
        await log(app, T("admin-protected", user=uname, reason=reason))
        return
    if DRY_RUN:
        await log(app, f"{head}  {T('action-dry-run')}")
        return
    try:
        await message.delete()
        await app.ban_chat_member(message.chat.id, uid)
        await log(app, f"{head}  {T('action-done')}")
    except Exception as e:
        await log(app, f"{head}  {T('action-failed', error=f'{type(e).__name__}: {e}')}")


@log_context
async def on_message(app: Any, message: Any) -> None:
    try:
        text = message.text or message.caption or ""
        if text:
            d = det.drugs_text(text)
            if d["drugs"]:
                detail = T("detail-drugs", matches=str(d["matches"]))
                await enforce(app, message, T("reason-drugs"), detail)
                return

        is_video = bool(message.video or message.animation or message.video_note)
        is_media = bool(
            message.photo
            or is_video
            or (
                message.document
                and (message.document.mime_type or "").startswith(("image/", "video/"))
            )
        )
        if not is_media:
            return

        tmpdir = tempfile.mkdtemp(prefix="modmsg_")
        try:
            path = await message.download(file_name=os.path.join(tmpdir, "media"))
            if not path:
                return
            r = det.nsfw_video(path) if is_video else det.nsfw_image(path)
            if r["nsfw"]:
                detail = T("detail-nsfw", labels=str(r["labels"]), score=str(r["score"]))
                await enforce(app, message, T("reason-nsfw"), detail)
            elif r.get("suspicious"):
                c = await det.cloud_confirm_nsfw(path)  # hybrid (kalit bo'lsa)
                if c and c.get("nsfw"):
                    detail = T("detail-cloud", sexual=str(c.get("sexual")))
                    await enforce(app, message, T("reason-nsfw-cloud"), detail)
                else:
                    cloud = T("cloud-none") if c is None else T("cloud-clean")
                    labels = str(r["susp_labels"])
                    await log(app, T("suspect-unconfirmed", labels=labels, cloud=cloud))
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
    except Exception as e:
        logger.error(T("message-error", error=f"{type(e).__name__}: {e}"))


@log_context
async def on_member(app: Any, update: Any) -> None:
    try:
        ncm = update.new_chat_member
        if ncm and ncm.user:
            joins[ncm.user.id] = time.time()
    except Exception:  # noqa: S110 - best-effort step: the error is ignored on purpose
        pass


async def setup(app: Any) -> Any:
    me = await app.get_me()
    chat = await app.get_chat(TARGET)
    admins.clear()
    async for m in app.get_chat_members(chat.id, filter=ChatMembersFilter.ADMINISTRATORS):
        if m.user:
            admins.add(m.user.id)
    admins.add(me.id)
    return me, chat


async def main(check: bool = False) -> None:
    monitoring.init_sentry(os.environ)
    logs.configure_logging()
    app = Client(SESSION, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    readiness = health.Readiness()
    server = health.serve(readiness, MOD_BOT_HTTP_PORT)
    beat: asyncio.Task[None] | None = None
    probe: asyncio.Task[None] | None = None
    try:
        me, chat = await setup(app)
        readiness.telegram_succeeded()
        await log(
            app,
            T(
                "startup",
                title=str(chat.title),
                chat_id=str(chat.id),
                username=str(me.username),
                dry_run=str(DRY_RUN),
                admins=str(len(admins)),
            ),
        )
        if check:
            logger.info(T("check-ok"))
            return
        app.add_handler(MessageHandler(on_message, filters.chat(TARGET) & ~filters.service))
        app.add_handler(ChatMemberUpdatedHandler(on_member))
        await log(app, T("listening"))
        readiness.started = True
        probe = asyncio.create_task(
            health.probe_telegram(readiness, lambda: app.invoke(Ping(ping_id=secrets.randbits(63))))
        )
        key = monitoring.heartbeat_key(os.environ)
        # Always started: without a key the loop still evaluates readiness and sends nothing.
        beat = asyncio.create_task(monitoring.heartbeat(key, "mod-bot", readiness.ready))
        await idle()  # type: ignore[no-untyped-call]  # pyrogram helper without type information
    finally:
        for task in (beat, probe):
            if task is not None:
                task.cancel()
        server.shutdown()
        server.server_close()
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main(check=("--check" in sys.argv)))
