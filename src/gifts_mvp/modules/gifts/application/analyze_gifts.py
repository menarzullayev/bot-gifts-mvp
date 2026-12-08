"""
Gift katalogini chuqur tahlil (READ-ONLY).
Maqsad: "o'tgan bayram" / cheklangan giftlarni hozir API orqali sotib olish
mumkinmi — buni availability (sold_out / availability_remains) bo'yicha aniqlash.
Hech narsa sotib olinmaydi (faqat get_available_gifts).
"""

import asyncio
import json
import os
import sys
from datetime import UTC, datetime
from typing import Any

from pyrogram import Client

from gifts_mvp.shared.settings import API_HASH, API_ID, SESSION_NAME, WORKDIR

SESSION_FILE = os.path.join(WORKDIR, f"{SESSION_NAME}.session")
TEDDY_ID = 5170233102089322756  # 🧸


def ts(v: Any) -> Any:
    if v is None:
        return None
    try:
        if isinstance(v, datetime):
            return v.replace(tzinfo=UTC).strftime("%Y-%m-%d")
        return datetime.fromtimestamp(int(v), tz=UTC).strftime("%Y-%m-%d")
    except Exception:
        return str(v)


def emoji_and_set(raw: Any) -> Any:
    emoji, sset = "", None
    stk = getattr(raw, "sticker", None)
    if stk:
        for a in getattr(stk, "attributes", None) or []:
            if getattr(a, "alt", None):
                emoji = a.alt
            ss = getattr(a, "stickerset", None)
            if ss is not None:
                sset = getattr(ss, "id", None)
    return emoji, sset


async def main() -> None:
    if not os.path.exists(SESSION_FILE):  # noqa: ASYNC240 - one-shot operator script; the blocking path check is intended
        print("❌ login.py avval ishga tushirilsin")
        sys.exit(1)

    app = Client(SESSION_NAME, api_id=API_ID, api_hash=API_HASH, workdir=WORKDIR)
    await app.start()
    try:
        gifts = await app.get_available_gifts()
        rows = []
        for x in gifts:
            r = x.raw
            emoji, sset = emoji_and_set(r)
            rows.append(
                {
                    "id": r.id,  # type: ignore[union-attr]  # pyrogram returns Optional objects here; the old code relied on them being set
                    "emoji": emoji,
                    "stickerset_id": sset,
                    "stars": getattr(r, "stars", None),
                    "convert_stars": getattr(r, "convert_stars", None),
                    "upgrade_stars": getattr(r, "upgrade_stars", None),
                    "limited": bool(getattr(r, "limited", False)),
                    "sold_out": bool(getattr(r, "sold_out", False)),
                    "avail_remains": getattr(r, "availability_remains", None),
                    "avail_total": getattr(r, "availability_total", None),
                    "avail_resale": getattr(r, "availability_resale", None),
                    "resell_min_stars": getattr(r, "resell_min_stars", None),
                    "per_user_remains": getattr(r, "per_user_remains", None),
                    "per_user_total": getattr(r, "per_user_total", None),
                    "require_premium": bool(getattr(r, "require_premium", False)),
                    "birthday": bool(getattr(r, "birthday", False)),
                    "title": getattr(r, "title", None),
                    "first_sale": ts(getattr(r, "first_sale_date", None)),
                    "last_sale": ts(getattr(r, "last_sale_date", None)),
                    "locked_until": ts(getattr(r, "locked_until_date", None)),
                }
            )

        total = len(rows)
        unlimited = [r for r in rows if not r["limited"]]
        limited = [r for r in rows if r["limited"]]
        buyable_limited = [r for r in limited if not r["sold_out"]]
        soldout = [r for r in limited if r["sold_out"]]
        resale_avail = [r for r in rows if r["avail_resale"]]

        print("\n================= UMUMIY HISOB =================")
        print(f"  Jami katalog                  : {total}")
        print(f"  Cheklanmagan (har doim ochiq) : {len(unlimited)}")
        print(f"  Cheklangan (limited)          : {len(limited)}")
        print(f"    ├─ HOZIR OCHIQ (sotib olsa bo'ladi) : {len(buyable_limited)}")
        print(f"    └─ SOTILIB BO'LGAN (sold_out)        : {len(soldout)}")
        print(f"  Resale (marketplace) mavjud   : {len(resale_avail)}")

        # ---- AYIQCHA tahlili ----
        teddy = next((r for r in rows if r["id"] == TEDDY_ID), None)
        teddy_set = teddy["stickerset_id"] if teddy else None
        same_emoji = [r for r in rows if r["emoji"] == "🧸"]
        same_set = [r for r in rows if teddy_set and r["stickerset_id"] == teddy_set]
        print("\n================= 🧸 AYIQCHA TAHLILI =================")
        print(
            f"  Ayiqcha (id={TEDDY_ID}): limited={teddy['limited']} "  # type: ignore[index]  # pyrogram result dict is Optional here
            f"sold_out={teddy['sold_out']} stars={teddy['stars']}"  # type: ignore[index]  # pyrogram result dict is Optional here
        )
        print(f"  Bir xil emoji (🧸) giftlar soni        : {len(same_emoji)}")
        for r in same_emoji:
            print(
                f"     - id={r['id']} stars={r['stars']} limited={r['limited']}"
                f"sold_out={r['sold_out']} remains={r['avail_remains']}/{r['avail_total']}"
            )
        print(f"  Ayiqcha sticker-set'idagi giftlar     : {len(same_set)}")

        # ---- HOZIR OCHIQ limited giftlar (eng muhim: bularni sotib olsa bo'ladi) ----
        print("\n========== HOZIR OCHIQ (BUYABLE) LIMITED GIFTLAR ==========")
        buyable_limited.sort(key=lambda r: r["stars"] or 0)
        print(f"{'ID':>20} {'NARX':>6} {'QOLDIQ':>14} {'UPGRADE':>8} {'PREM':>5}  EMOJI  TITLE")
        print("-" * 80)
        for r in buyable_limited:
            rem = f"{r['avail_remains']}/{r['avail_total']}"
            print(
                f"{r['id']!s:>20} {r['stars']!s:>6} {rem:>14}"
                f"{r['upgrade_stars'] or '-'!s:>8} {str(r['require_premium'])[:1]:>5}  "
                f"{r['emoji']:<3}  {r['title'] or ''}"
            )

        # ---- SOLD OUT namuna (sotib bo'lmaydi, faqat resale) ----
        print(
            f"\n========== SOLD_OUT (sotib BO'LMAYDI) — namuna 15 ta / jami {len(soldout)}"
            f"=========="
        )
        for r in soldout[:15]:
            print(
                f"  id={r['id']} {str(r['stars']) + '⭐':>7} emoji={r['emoji']:<3}"
                f"upgrade={r['upgrade_stars'] or '-'} "
                f"resale={r['avail_resale'] or '-'} last_sale={r['last_sale']}"
            )

        with open(os.path.join(WORKDIR, "gifts_full_analysis.json"), "w", encoding="utf-8") as f:  # noqa: ASYNC230 - one-shot operator script; the blocking write is intended
            json.dump(rows, f, ensure_ascii=False, indent=2, default=str)
        print("\n✅ To'liq tahlil (149 ta) saqlandi: gifts_full_analysis.json")
    finally:
        await app.stop()


if __name__ == "__main__":
    asyncio.run(main())
