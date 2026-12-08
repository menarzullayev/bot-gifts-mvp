"""
Recent Actions (admin log) dan O'CHIRILGAN media'ni yuklab, detektorni SINAYDI.
Maqsad: adminlar qo'lda o'chirgan real NSFW misollarda modelimiz recall'ini o'lchash.

XAVFSIZLIK / AXLOQ:
  - Faqat KATTALAR (18+) spam-kontentini moderatsiya modelini baholash uchun.
  - Skript media'ni avtomatik detektor orqali o'tkazadi; faqat skor/yorliq STATISTIKA chiqaradi.
  - 🚨 Agar biror kontent voyaga yetmaganlar bilan bog'liq bo'lsa: NOQONUNIY. Telegram'ga
    report qiling, darhol o'chiring, SAQLAMANG. Sinov tugagach NSFW/ papkasini tozalang.

Ishlatish:
    ./venv/bin/python mod_fetch_nsfw.py
"""

import asyncio
import csv
import os
from typing import Any

from pyrogram import Client, types

from gifts_mvp.modules.moderation.infrastructure import detector as det
from gifts_mvp.shared.settings import API_HASH, API_ID, MEDIA_ROOT, WORKDIR

SESSION = "gift_research"  # @narzullayevs (admin)
TARGET = "uzdevcommunity"
NSFW_DIR = os.path.join(MEDIA_ROOT, "NSFW")
SCAN_EVENTS = 500  # nechta delete-event ko'rib chiqish
MAX_MEDIA = 120  # ko'pi bilan nechta media yuklash
MAX_BYTES = 25 * 1024 * 1024  # 25MB dan katta media o'tkazib yuboriladi


def media_kind(msg: Any) -> Any:
    if msg.photo:
        return ("photo", ".jpg", False)
    if msg.video:
        return ("video", ".mp4", True)
    if msg.animation:
        return ("animation", ".mp4", True)
    if getattr(msg, "video_note", None):
        return ("video_note", ".mp4", True)
    if getattr(msg, "sticker", None):
        return None
    if msg.document:
        mime = msg.document.mime_type or ""
        if mime.startswith("image/"):
            return ("doc-image", ".bin", False)
        if mime.startswith("video/"):
            return ("doc-video", ".bin", True)
    return None


async def main() -> None:
    os.makedirs(NSFW_DIR, exist_ok=True)
    app = Client(SESSION, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    rows = []
    n_media = n_nsfw = n_susp = n_missed = n_drug = n_events = 0
    try:
        chat = await app.get_chat(TARGET)
        print(f"Guruh: {chat.title}  | admin-log o'qilyapti (delete-events)...")  # type: ignore[union-attr]  # pyrogram returns Optional objects here; the old code relied on them being set
        async for ev in app.get_chat_event_log(
            chat.id,  # type: ignore[union-attr, arg-type]  # pyrogram returns Optional objects here
            filters=types.ChatEventLogFilters(message_deletions=True),
            limit=SCAN_EVENTS,
        ):
            n_events += 1
            msg = ev.deleted_message  # type: ignore[attr-defined]  # kurigram event stubs omit deleted_message; the attribute exists at runtime
            if not msg:
                continue
            cap = msg.caption or msg.text or ""
            drug = det.drugs_text(cap)
            if drug["drugs"]:
                n_drug += 1
            kind = media_kind(msg)
            if not kind:
                if drug["drugs"]:
                    rows.append(
                        {
                            "event": ev.id,
                            "file": "(matn)",
                            "kind": "text",
                            "nsfw": "",
                            "score": "",
                            "labels": "",
                            "suspicious": "",
                            "drug_text": True,
                            "drug_words": ";".join(drug["matches"]),
                        }
                    )
                continue
            if n_media >= MAX_MEDIA:
                continue
            name, ext, is_video = kind
            try:
                path = await app.download_media(
                    msg, file_name=os.path.join(NSFW_DIR, f"evt{ev.id}{ext}")
                )
            except Exception as e:
                print(f"  yuklash xatosi evt{ev.id}: {type(e).__name__}")
                continue
            # download_media returns a list for multi-file downloads; only one path is handled.
            if not isinstance(path, str) or not path or os.path.getsize(path) > MAX_BYTES:  # noqa: ASYNC240 - one-shot operator script; the blocking path check is intended
                if isinstance(path, str) and os.path.exists(path):  # noqa: ASYNC240 - one-shot operator script; the blocking path check is intended
                    os.remove(path)
                continue
            n_media += 1
            try:
                r = det.nsfw_video(path) if is_video else det.nsfw_image(path)
            except Exception as e:
                r = {
                    "nsfw": False,
                    "score": 0.0,
                    "labels": [],
                    "suspicious": False,
                    "susp_labels": [],
                }
                print(f"  detektor xatosi evt{ev.id}: {type(e).__name__}: {e}")
            if r["nsfw"]:
                n_nsfw += 1
            elif r.get("suspicious"):
                n_susp += 1
            else:
                n_missed += 1
            rows.append(
                {
                    "event": ev.id,
                    "file": os.path.basename(path),
                    "kind": name,
                    "nsfw": r["nsfw"],
                    "score": r["score"],
                    "labels": ";".join(r["labels"]),
                    "suspicious": r.get("suspicious"),
                    "drug_text": drug["drugs"],
                    "drug_words": ";".join(drug["matches"]),
                }
            )
            if n_media % 10 == 0:
                print(f"  ... {n_media} media qayta ishlandi")

        # CSV
        csv_path = os.path.join(NSFW_DIR, "results.csv")
        with open(csv_path, "w", newline="", encoding="utf-8") as f:  # noqa: ASYNC230 - one-shot operator script; the blocking write is intended
            w = csv.DictWriter(
                f,
                fieldnames=[
                    "event",
                    "file",
                    "kind",
                    "nsfw",
                    "score",
                    "labels",
                    "suspicious",
                    "drug_text",
                    "drug_words",
                ],
            )
            w.writeheader()
            w.writerows(rows)

        # Hisobot
        print("\n================= ALAYHISLAR (admin tomonidan o'chirilgan) =================")
        print(f"  Ko'rilgan delete-event       : {n_events}")
        print(f"  Yuklab tahlil qilingan media : {n_media}")
        print(f"  ─ NSFW deb aniqlandi (✅)     : {n_nsfw}")
        print(f"  ─ Shubhali (cloud kerak)     : {n_susp}")
        print(f"  ─ AniqlanMAdi (review/tune)  : {n_missed}")
        print(f"  Narkotik-matn signali        : {n_drug}")
        if n_media:
            print(
                f"\n  📊 NSFW recall (aniq)        : {n_nsfw}/{n_media} ="
                f"{100 * n_nsfw / n_media:.0f}%"
            )
            print(
                f"  📊 NSFW + shubhali           : {n_nsfw + n_susp}/{n_media} ="
                f"{100 * (n_nsfw + n_susp) / n_media:.0f}%"
            )
        print(f"\n  CSV: {csv_path}")
        print(
            "  ⚠️ Sinov tugagach: NSFW/ papkasini tozalang (rm -rf). CSAM bo'lsa ->"
            "Telegram'ga report."
        )
    finally:
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
