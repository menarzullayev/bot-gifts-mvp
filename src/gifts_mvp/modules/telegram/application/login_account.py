"""
Istalgan akkauntni alohida sessiya sifatida ulash (masalan Premium akkaunt).
Mavjud api_id / api_hash QAYTA ISHLATILADI — ular ilovani belgilaydi, akkauntni emas.

Ishlatish (sessiya nomini bering):
    ./venv/bin/python login_account.py premium
    ./venv/bin/python login_account.py ish_akkaunti

Har bir nom uchun alohida <nom>.session fayli yaratiladi.
Birinchi marta: telefon raqam -> Telegramdan kelgan KOD -> (2FA bo'lsa parol).
"""

import asyncio
import sys

from pyrogram import Client

from gifts_mvp.shared.settings import API_HASH, API_ID, WORKDIR  # api_id/api_hash QAYTA ishlatiladi


async def main(session_name: str) -> None:
    app = Client(
        session_name,
        api_id=API_ID,
        api_hash=API_HASH,
        workdir=WORKDIR,
        app_version="EmojiMVP 0.1",
        device_model="ResearchScript",
    )
    await app.start()
    me = await app.get_me()
    print("\n================ ✅ ULANDI ================")
    print(f"  Sessiya    : {session_name}.session")
    print(f"  User ID    : {me.id}")
    print(f"  Username   : {('@' + me.username) if me.username else '(yoq)'}")
    print(f"  Ism        : {me.first_name} {me.last_name or ''}".rstrip())
    print(f"  PREMIUM    : {'✅ HA' if me.is_premium else '❌ Yoq'}")
    print("==========================================")
    if not me.is_premium:
        print("⚠️  Bu akkaunt Premium EMAS. Custom emoji'ni ISHLATISH uchun Premium kerak.")
    await app.stop()


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) > 1 else input("Sessiya nomi (masalan 'premium'): ").strip()
    if not name:
        print("❌ Sessiya nomi kerak.")
        sys.exit(1)
    asyncio.run(main(name))
