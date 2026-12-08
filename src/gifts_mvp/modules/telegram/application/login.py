"""
1-QADAM: LOGIN (interaktiv).

Bu skriptni O'ZINGIZ terminalda ishga tushiring:
    cd /home/nsn/Telegram/gifts_mvp
    ./venv/bin/python login.py

Birinchi marta ishga tushganda kurigram quyidagilarni so'raydi:
  1) Telefon raqamingiz (xalqaro formatda, masalan: +99890XXXXXXX)
  2) Telegram ilovangizga kelgan tasdiqlash KODI
  3) (agar yoqilgan bo'lsa) 2-bosqichli parol (2FA)

Muvaffaqiyatli login'dan so'ng "<SESSION_NAME>.session" fayli yaratiladi va
keyingi barcha skriptlar qayta login so'ramaydi.

DIQQAT: bu faqat login + akkaunt ma'lumotini o'qiydi. Hech narsa sotib olmaydi.
"""

import asyncio

from pyrogram import Client

from gifts_mvp.shared.settings import API_HASH, API_ID, SESSION_NAME, WORKDIR


async def main() -> None:
    app = Client(
        SESSION_NAME,
        api_id=API_ID,
        api_hash=API_HASH,
        workdir=WORKDIR,
        app_version="GiftResearchMVP 0.1",
        device_model="ResearchScript",
    )
    # start() birinchi marta interaktiv login qiladi (telefon + kod).
    await app.start()
    me = await app.get_me()
    print("\n================ ✅ LOGIN MUVAFFAQIYATLI ================")
    print(f"  User ID    : {me.id}")
    print(f"  Username   : @{me.username}" if me.username else "  Username   : (yo'q)")
    print(f"  First name : {me.first_name}")
    print(f"  Last name  : {me.last_name or ''}")
    print(f"  Premium    : {bool(me.is_premium)}")
    print(f"  Phone      : {me.phone_number or '(maxfiy)'}")
    print("=========================================================")
    print(f"Session fayli saqlandi: {WORKDIR}/{SESSION_NAME}.session")
    print("Endi read-only testlarni ishga tushiring:  ./venv/bin/python readonly_tests.py")
    await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
