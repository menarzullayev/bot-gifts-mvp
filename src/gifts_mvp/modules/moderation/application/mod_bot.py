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
"""

import asyncio
import os
import shutil
import sys
import tempfile
import time
from typing import Any

from pyrogram import Client, filters, idle
from pyrogram.enums import ChatMembersFilter
from pyrogram.handlers import ChatMemberUpdatedHandler, MessageHandler

from gifts_mvp.modules.moderation.infrastructure import detector as det
from gifts_mvp.shared import monitoring
from gifts_mvp.shared.settings import API_HASH, API_ID, WORKDIR

# ================= SOZLAMALAR =================
SESSION = "gift_research"  # @narzullayevs (guruh admini)
TARGET = "uzdevcommunity"  # @uzdevcommunity
DRY_RUN = True  # True = faqat log; False = o'chirish+ban
LOG_TO_SAVED = True  # log'ni Saved Messages'ga ham yuborish
FLOOD_WINDOW = 600  # yangi a'zo oynasi (sekund)
# ==============================================

admins: set[int] = set()
joins: dict[int, float] = {}  # user_id -> join timestamp


async def log(app: Any, text: Any) -> None:
    print(text, flush=True)
    if LOG_TO_SAVED:
        try:  # noqa: SIM105 - best-effort step: the error is ignored on purpose
            await app.send_message("me", text)
        except Exception:  # noqa: S110 - best-effort step: the error is ignored on purpose
            pass


async def enforce(app: Any, message: Any, reason: Any, detail: Any) -> None:
    u = message.from_user
    uid = u.id if u else None
    uname = ("@" + u.username) if (u and u.username) else f"id{uid}"
    new_flag = " 🆕yangi-a'zo" if (uid in joins and time.time() - joins[uid] < FLOOD_WINDOW) else ""
    head = f"{'🟡[DRY]' if DRY_RUN else '🔴[ENFORCE]'} {reason}{new_flag} | {uname} | {detail}"
    if uid in admins:
        await log(app, f"⚪ admin himoyada: {uname} | {reason} (o'tkazildi)")
        return
    if DRY_RUN:
        await log(app, head + "  → (dry-run: harakat qilinmadi)")
        return
    try:
        await message.delete()
        await app.ban_chat_member(message.chat.id, uid)
        await log(app, head + "  → ✅ xabar o'chirildi + foydalanuvchi ban qilindi")
    except Exception as e:
        await log(app, head + f"  → ❌ harakat xatosi: {type(e).__name__}: {e}")


async def on_message(app: Any, message: Any) -> None:
    try:
        text = message.text or message.caption or ""
        if text:
            d = det.drugs_text(text)
            if d["drugs"]:
                await enforce(app, message, "NARKOTIK(matn)", f"so'zlar={d['matches']}")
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
                await enforce(app, message, "NSFW(18+)", f"labels={r['labels']} score={r['score']}")
            elif r.get("suspicious"):
                c = det.cloud_confirm_nsfw(path)  # hybrid (kalit bo'lsa)
                if c and c.get("nsfw"):
                    await enforce(app, message, "NSFW(cloud)", f"sexual={c.get('sexual')}")
                else:
                    await log(
                        app,
                        f"🟠 shubhali, tasdiqlanmadi: {r['susp_labels']}"
                        f"({'cloud yo`q' if c is None else 'cloud toza'})",
                    )
        finally:
            shutil.rmtree(tmpdir, ignore_errors=True)
    except Exception as e:
        print(f"on_message xato: {type(e).__name__}: {e}", flush=True)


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


async def main(check: Any = False) -> None:
    monitoring.init_sentry(os.environ)
    app = Client(SESSION, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    beat: asyncio.Task[None] | None = None
    try:
        me, chat = await setup(app)
        await log(
            app,
            f"🤖 Moderatsiya | guruh='{chat.title}' (id={chat.id}) | akkaunt=@{me.username} "
            f"| DRY_RUN={DRY_RUN} | adminlar={len(admins)}",
        )
        if check:
            print("✅ Tekshiruv OK — ulanish, guruh va adminlar yuklandi. (chiqildi)")
            return
        app.add_handler(MessageHandler(on_message, filters.chat(TARGET) & ~filters.service))
        app.add_handler(ChatMemberUpdatedHandler(on_member))
        await log(app, "👂 Tinglash boshlandi. To'xtatish: Ctrl+C")
        key = monitoring.heartbeat_key(os.environ)
        if key:
            beat = asyncio.create_task(
                monitoring.heartbeat(key, "mod-bot", lambda: bool(app.is_connected))
            )
        await idle()  # type: ignore[no-untyped-call]  # pyrogram helper without type information
    finally:
        if beat is not None:
            beat.cancel()
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main(check=("--check" in sys.argv)))
