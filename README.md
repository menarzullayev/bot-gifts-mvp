# Kurigram Telegram Gifts — Research MVP

Telegram akkauntni **kurigram** (Pyrogram fork) orqali ulab, Gifts API bilan
ishlash imkoniyatini **read-only** tekshirish uchun MVP.

> ⚠️ Bu MVP **hech narsa sotib olmaydi**, **Stars sarflamaydi**, **marketplace
> operatsiyasini bajarmaydi**. Faqat login + o'qish testlari.

## Tuzilma
```
gifts_mvp/
├── venv/                 # virtual muhit (kurigram 2.2.23 + tgcrypto)
├── config.py             # API_ID / API_HASH  (MAXFIY — bermang!)
├── login.py              # 1-qadam: interaktiv login (telefon + kod)
├── readonly_tests.py     # 2-qadam: read-only testlar
├── pyproject.toml        # kutubxonalar (uv sync --frozen)
├── uv.lock
└── README.md
```

## Foydalanish

### 1) Login (siz o'zingiz, terminalda — telefon + kod kerak)
```bash
cd /home/nsn/Telegram/gifts_mvp
./venv/bin/python login.py
```
So'raydi: telefon raqam → Telegramga kelgan kod → (agar bo'lsa) 2FA parol.
Muvaffaqiyatda `gift_research.session` yaratiladi.

### 2) Read-only testlar
```bash
./venv/bin/python readonly_tests.py
```
Chiqaradi: akkaunt ma'lumoti, self-xabar, gift katalogidan dastlabki 10 ta.

## Mavjud gift metodlari (kurigram 2.2.23 — tekshirilgan)
| Metod | Imzo | Tur |
|---|---|---|
| `get_available_gifts()` | `() -> List[Gift]` | read |
| `send_gift(chat_id, gift_id, ...)` | gift yuborish | **write/Stars** |
| `transfer_gift(owned_gift_id, new_owner_chat_id, ...)` | transfer | **write** |
| `search_gifts_for_resale(gift_id, order, ...)` | marketplace izlash | read |
| `set_gift_resale_price(owned_gift_id, price)` | resale narx | **write** |

Import yo'li: hammasi `pyrogram.Client` metodlari (`app.get_available_gifts()`).

## Xavfsizlik
- `config.py` va `*.session` — **maxfiy**. Bermang/commit qilmang (`.gitignore` da).
- userbot avtomatlashtirish Telegram ToS bo'yicha xavf tug'diradi (FLOOD_WAIT/ban).
- Kredensiallarni yangilash: https://my.telegram.org → API development tools.
