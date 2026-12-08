"""
Matnlardan animatsion custom emoji to'plamini YARATADI (MTProto, userbot).
Oqim: matn -> .tgs (emoji_gen) -> messages.UploadMedia -> stickers.CreateStickerSet(emojis=True)

Ishlatish:
    ./venv/bin/python create_emoji_set.py <short_name> "<Title>" ALI NODIRA SHOX
    ./venv/bin/python create_emoji_set.py            # default test to'plam

Eslatma: custom_emoji to'plamini ISHLATISH uchun Premium kerak (premium sessiya bor).
To'plamni o'chirish: @Stickers bot -> /delpack, yoki stickers.deleteStickerSet.
"""

import asyncio
import os
import sys

from pyrogram import Client, raw

from gifts_mvp.modules.emoji.infrastructure.emoji_gen import OUT_DIR, make_text_tgs
from gifts_mvp.shared.settings import API_HASH, API_ID, WORKDIR

SESSION = "premium"
KEYWORD = "⭐"  # har bir emoji'ga biriktiriladigan kalit (reference ham ⭐)


async def upload_tgs(app, path):
    """.tgs faylni yuklab, InputDocument qaytaradi."""
    sent = await app.save_file(path)  # -> InputFile
    media = await app.invoke(
        raw.functions.messages.UploadMedia(
            peer=raw.types.InputPeerSelf(),
            media=raw.types.InputMediaUploadedDocument(
                mime_type="application/x-tgsticker",
                file=sent,
                attributes=[raw.types.DocumentAttributeFilename(file_name=os.path.basename(path))],
            ),
        )
    )
    doc = media.document
    return raw.types.InputDocument(
        id=doc.id, access_hash=doc.access_hash, file_reference=doc.file_reference
    )


async def main(short_name, title, names):
    os.makedirs(OUT_DIR, exist_ok=True)
    app = Client(SESSION, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    try:
        me = await app.get_me()
        print(f"Akkaunt: @{me.username} (premium={me.is_premium})")
        items = []
        for name in names:
            path = os.path.join(OUT_DIR, f"{name}.tgs")
            size = make_text_tgs(name, path)
            doc = await upload_tgs(app, path)
            items.append(raw.types.InputStickerSetItem(document=doc, emoji=KEYWORD))
            print(f"  ✓ {name}  ({size} b) generatsiya + yuklandi")

        print(f"\nTo'plam yaratilyapti: '{title}'  (short_name={short_name}) ...")
        res = await app.invoke(
            raw.functions.stickers.CreateStickerSet(
                user_id=raw.types.InputUserSelf(),
                title=title,
                short_name=short_name,
                stickers=items,
                emojis=True,  # <-- custom emoji to'plami
            )
        )
        sn = res.set.short_name
        print("\n================ ✅ TO'PLAM YARATILDI ================")
        print(f"  Title      : {res.set.title}")
        print(f"  short_name : {sn}")
        print(f"  count      : {res.set.count}")
        print(f"  HAVOLA     : https://t.me/addemoji/{sn}")
        print("=====================================================")
    except Exception as e:
        print("❌ XATO:", type(e).__name__, "-", e)
    finally:
        await app.stop()


if __name__ == "__main__":
    short_name = sys.argv[1] if len(sys.argv) > 1 else "auto_emoji_mvp_test1"
    title = sys.argv[2] if len(sys.argv) > 2 else "Auto Emoji MVP Test"
    names = sys.argv[3:] if len(sys.argv) > 3 else ["ALI", "NODIRA", "SHOX"]
    asyncio.run(main(short_name, title, names))
