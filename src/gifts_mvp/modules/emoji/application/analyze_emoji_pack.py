"""
Telegram custom emoji / sticker pack'ni RAW analiz qiladi (READ-ONLY).
messages.GetStickerSet orqali to'plamni olib, har bir emoji'ning formati,
o'lchami, o'lchamlari (w/h), davomiyligi va qaysi emoji ekanini chiqaradi.

Ishlatish:
    ./venv/bin/python analyze_emoji_pack.py UKTAMOVANIMATED premium
    ./venv/bin/python analyze_emoji_pack.py <short_name> <session>
"""

import asyncio
import json
import sys
from collections import Counter
from typing import Any

from pyrogram import Client, raw

from gifts_mvp.shared.settings import API_HASH, API_ID, WORKDIR

MIME_LABEL = {
    "application/x-tgsticker": ".tgs (Lottie animatsion)",
    "video/webm": ".webm (VP9 video)",
    "image/webp": ".webp (statik)",
    "image/png": ".png (statik)",
}


def attr(doc: Any, typename: Any) -> Any:
    for a in doc.attributes:
        if type(a).__name__ == typename:
            return a
    return None


async def main(short_name: Any, session: Any) -> None:
    app = Client(session, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    try:
        res = await app.invoke(
            raw.functions.messages.GetStickerSet(  # type: ignore[attr-defined]  # kurigram re-exports raw types implicitly
                stickerset=raw.types.InputStickerSetShortName(short_name=short_name),  # type: ignore[attr-defined]  # kurigram re-exports raw types implicitly
                hash=0,
            )
        )
        s = res.set
        docs = res.documents

        print("================= SET METADATA =================")
        print(f"  title        : {s.title}")
        print(f"  short_name   : {s.short_name}")
        print(f"  id           : {s.id}")
        print(f"  access_hash  : {s.access_hash}")
        print(f"  count        : {s.count}")
        print(
            f"  emojis(type) : {getattr(s, 'emojis', False)}  | animated(tgs):"
            f"{getattr(s, 'animated', False)}  | videos(webm): {getattr(s, 'videos', False)}"
        )
        print(f"  documents olindi: {len(docs)}")

        # format taqsimoti
        mimes = Counter(d.mime_type for d in docs)
        print("\n================= FORMAT TAQSIMOTI =================")
        for m, c in mimes.items():
            print(f"  {c:>3} ta  {MIME_LABEL.get(m, m)}")

        # o'lcham statistikasi
        sizes = [d.size for d in docs]
        if sizes:
            print("\n================= FAYL O'LCHAMLARI =================")
            print(
                f"  min: {min(sizes)} b | max: {max(sizes)} b | o'rtacha:"
                f"{sum(sizes) // len(sizes)} b"
            )

        rows = []
        for d in docs:
            ce = attr(d, "DocumentAttributeCustomEmoji") or attr(d, "DocumentAttributeSticker")
            vid = attr(d, "DocumentAttributeVideo")
            img = attr(d, "DocumentAttributeImageSize")
            dim = vid or img
            rows.append(
                {
                    "id": d.id,
                    "emoji": getattr(ce, "alt", None),
                    "mime": d.mime_type,
                    "size_bytes": d.size,
                    "w": getattr(dim, "w", None),
                    "h": getattr(dim, "h", None),
                    "duration": getattr(vid, "duration", None),
                    "is_custom_emoji": type(ce).__name__ == "DocumentAttributeCustomEmoji"
                    if ce
                    else False,
                    "free": getattr(ce, "free", None),
                    "dc_id": d.dc_id,
                }
            )

        print("\n================= DASTLABKI 20 EMOJI =================")
        print(f"  {'#':>3} {'EMOJI':>6} {'FORMAT':>11} {'BAYT':>8} {'WxH':>9} {'DUR':>5}")
        print("  " + "-" * 56)
        for i, r in enumerate(rows[:20], 1):
            fmt = r["mime"].split("/")[-1].replace("x-tgsticker", "tgs")
            wh = f"{r['w']}x{r['h']}" if r["w"] else "-"
            dur = f"{r['duration']}" if r["duration"] is not None else "-"
            print(f"  {i:>3} {r['emoji']!s:>6} {fmt:>11} {r['size_bytes']!s:>8} {wh:>9} {dur:>5}")

        # RAW (birinchi 2 ta document) + set metadata
        rawpath = f"{WORKDIR}/emoji_{short_name}_raw.txt"
        with open(rawpath, "w", encoding="utf-8") as f:  # noqa: ASYNC230 - one-shot operator script; the blocking write is intended
            f.write("===== StickerSet (set) RAW =====\n")
            f.write(str(s) + "\n\n")
            for i, d in enumerate(docs[:2], 1):
                f.write(f"===== Document #{i} RAW =====\n{d}\n\n")
        jsonpath = f"{WORKDIR}/emoji_{short_name}.json"
        with open(jsonpath, "w", encoding="utf-8") as f:  # noqa: ASYNC230 - one-shot operator script; the blocking write is intended
            json.dump(
                {
                    "set": {
                        "title": s.title,
                        "short_name": s.short_name,
                        "id": s.id,
                        "count": s.count,
                        "emojis": getattr(s, "emojis", False),
                        "animated": getattr(s, "animated", False),
                        "videos": getattr(s, "videos", False),
                    },
                    "items": rows,
                },
                f,
                ensure_ascii=False,
                indent=2,
                default=str,
            )
        print(f"\n✅ RAW saqlandi : {rawpath}")
        print(f"✅ JSON saqlandi: {jsonpath}")
    except Exception as e:
        print("❌ XATO:", type(e).__name__, "-", e)
    finally:
        await app.stop()


if __name__ == "__main__":
    short_name = sys.argv[1] if len(sys.argv) > 1 else "UKTAMOVANIMATED"
    session = sys.argv[2] if len(sys.argv) > 2 else "premium"
    asyncio.run(main(short_name, session))
