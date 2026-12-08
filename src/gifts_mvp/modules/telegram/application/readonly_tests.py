"""
2-QADAM: READ-ONLY TESTLAR.

Avval login.py ishga tushirilgan va session yaratilgan bo'lishi kerak.
    ./venv/bin/python readonly_tests.py

Bajariladigan testlar (FAQAT O'QISH + bitta zararsiz self-xabar):
  [Test 3] Akkaunt ma'lumoti (id, username, ism, premium)
  [Test 4] O'zingizga (Saved Messages) test xabar yuborish
  [Test 5/6] Gift katalogini o'qish — dastlabki 10 ta gift (id, nom, narx, qoldiq)

HECH QANDAY xarid yo'q. Stars sarflanmaydi. Marketplace operatsiyasi yo'q.
get_available_gifts() — bu sof read-only chaqiruv (faqat katalogni qaytaradi).
"""

import asyncio
import os
import sys
from typing import Any

from pyrogram import Client

from gifts_mvp.shared.settings import API_HASH, API_ID, SESSION_NAME, WORKDIR

SESSION_FILE = os.path.join(WORKDIR, f"{SESSION_NAME}.session")


def fld(obj: Any, *names: Any, default: Any = None) -> Any:
    """Bir nechta nomdan birinchi mavjud atributni xavfsiz oladi."""
    for n in names:
        v = getattr(obj, n, None)
        if v is not None:
            return v
    return default


async def main() -> None:
    if not os.path.exists(SESSION_FILE):  # noqa: ASYNC240 - one-shot operator script; the blocking path check is intended
        print("❌ Session topilmadi. Avval login qiling:")
        print("   ./venv/bin/python login.py")
        sys.exit(1)

    app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    try:
        # ---------- Test 3: Akkaunt ma'lumoti ----------
        me = await app.get_me()
        uname = ("@" + me.username) if me.username else "(yo'q)"
        print("\n========== [Test 3] AKKAUNT MA'LUMOTI ==========")
        print(f"  User ID    : {me.id}")
        print(f"  Username   : {uname}")
        print(f"  First name : {me.first_name}")
        print(f"  Last name  : {me.last_name or ''}")
        print(f"  Premium    : {bool(me.is_premium)}")

        # ---------- Test 4: O'zimga test xabar ----------
        print("\n========== [Test 4] SELF-MESSAGE TEST ==========")
        msg = await app.send_message(
            "me",
            "✅ Kurigram MVP — read-only test xabari.\n"
            "Bu avtomatik yuborilgan test. Hech narsa sotib olinmadi, Stars sarflanmadi.",
        )
        print(f"  Xabar yuborildi. message_id = {msg.id}  (Saved Messages)")  # type: ignore[union-attr]  # pyrogram returns Optional objects here; the old code relied on them being set

        # ---------- Test 5/6: Gift katalogi (read-only) ----------
        print("\n========== [Test 5/6] GIFT KATALOGI (faqat o'qish) ==========")
        gifts = await app.get_available_gifts()
        print(f"  Katalogdagi jami gift turlari: {len(gifts)}")
        print("  Dastlabki 10 tasi:\n")
        print(
            f"  {'#':>2} {'GIFT ID':>20}  {'NARX':>8}  {'LIMITED':>7} {'SOLD_OUT':>8}  NOMI/EMOJI"
        )
        print("  " + "-" * 78)
        for i, g in enumerate(gifts[:10], 1):
            emoji = fld(fld(g, "sticker"), "emoji", default="") or ""
            name = fld(g, "title", "name", default="") or emoji or "(oddiy gift)"
            price = fld(g, "star_count", default="?")
            limited = bool(fld(g, "is_limited", default=False))
            sold_out = bool(fld(g, "is_sold_out", default=False))
            # qoldiq (agar limited bo'lsa) — turli versiyalarda maydon nomi farq qiladi
            limits = fld(g, "overall_limits", "user_limits")
            remain = ""
            if limits is not None:
                rem = fld(limits, "remaining", "available", "remains")
                tot = fld(limits, "total", "max")
                if rem is not None or tot is not None:
                    remain = f"  (qoldiq: {rem}/{tot})"
            print(
                f"  {i:>2} {g.id!s:>20}  {str(price) + '⭐':>8}  {limited!s:>7}"
                f"{sold_out!s:>8}  {name}{remain}"
            )

        print("\n✅ Barcha read-only testlar yakunlandi. Hech narsa sotib olinmadi.")
    finally:
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
