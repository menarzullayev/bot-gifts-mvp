# Kurigram Telegram Gifts — Research MVP

Telegram akkauntni **kurigram** (Pyrogram fork) orqali ulab, Gifts API bilan
ishlash imkoniyatini **read-only** tekshirish uchun MVP.

> ⚠️ Bu MVP **hech narsa sotib olmaydi**, **Stars sarflamaydi**, **marketplace
> operatsiyasini bajarmaydi**. Faqat login + o'qish testlari.

## Tuzilma
```
gifts_mvp/
├── src/gifts_mvp/        # kod: shared/ va modules/ (qatlamlar: AGENTS.md)
├── tests/                # pytest (characterization/ ham shu yerda)
├── secrets/              # sops bilan shifrlangan qiymatlar (hozir bo'sh andoza)
├── .env.example         # faqat o'zgaruvchi nomlari; nusxasini .env qiling
├── pyproject.toml        # kutubxonalar, ruff/mypy/import-linter sozlamalari
├── uv.lock
└── README.md
```

Sozlash: `uv sync --locked --all-groups`, so'ng `.env.example` dan `.env` yarating.
Qiymatlar muhit o'zgaruvchisidan o'qiladi (`TG_API_ID`, `TG_API_HASH`, ...).
Monitoring: `HC_PING_KEY`, `SENTRY_DSN` bo'sh bo'lsa o'chiq. Moderatsiya boti: `MOD_BOT_LANG`
(`uz` yoki `en`, standart `uz`) va `MOD_BOT_HTTP_PORT` (standart `8756`), 127.0.0.1 da
`/health`, `/ready`, `/metrics`.

Testlar: `uv run pytest -q`. Hujjatlar: [AGENTS.md](AGENTS.md), [SECURITY.md](SECURITY.md).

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
- `.env`, `*.session` va sops qiymatlari — **maxfiy**. Bermang/commit qilmang (`.gitignore` da).
  Batafsil: [SECURITY.md](SECURITY.md).
- userbot avtomatlashtirish Telegram ToS bo'yicha xavf tug'diradi (FLOOD_WAIT/ban).
- Kredensiallarni yangilash: https://my.telegram.org → API development tools.
