# Agentlar uchun qo'llanma

Bu fayl AI agentlar va yangi dasturchilar uchun. Asosiy hujjat: `README.md`.

## Tuzilma

- `src/gifts_mvp/shared/` — umumiy: sozlamalar, i18n (Fluent), loglar, monitoring, health.
- `src/gifts_mvp/modules/<modul>/application/` — skriptlar va ish oqimlari (CLI, bot).
- `src/gifts_mvp/modules/<modul>/infrastructure/` — tashqi xizmatlar (detektor, emoji generatori).
- `tests/` — pytest. `tests/characterization/` eski xatti-harakatni qayd etadi.

Qatlam qoidasi (`[tool.importlinter]`): `application` `infrastructure`ni ishlatadi, teskarisi taqiqlangan;
`shared` modullarga bog'lanmaydi. Qoidani buzadigan import CI'da yiqiladi.

## Buyruqlar

```bash
uv sync --locked --all-groups
uv run ruff format --check . && uv run ruff check .
uv run mypy
uv run pytest -q
uv build
```

CI xuddi shu qadamlarni ishlatadi (`menarzullayev/.github` `ci-python.yml@v1.2.1`).

## Qoidalar

- Python 3.14, `uv` bilan. Yangi bog'liqlik: `uv add`, lock fayl birga commit qilinadi.
- Kod, buyruq va identifikatorlar inglizcha; foydalanuvchiga ko'rinadigan matnlar Fluent
  (`shared/locales/<til>/*.ftl`) orqali, uz/en/ru bir xil kalitlar to'plami bilan.
- `# type: ignore` va `ignore_errors` ishlatilmaydi. Istisno faqat `ignore_missing_imports`
  (tipsiz uchinchi tomon paketlari) va izohli `shortcut:` yozuvi bilan.
- Maxfiy qiymatlar kodga, logga, commit yoki chatga yozilmaydi. Faqat nomlar `.env.example`da.
- Session fayllari, `moderation.db` va shaxsiy ma'lumotlar (`*.txt` eksport) repozitoriyada bo'lmaydi.
- Commit: Conventional Commits. Protected branch'ga to'g'ridan-to'g'ri push qilinmaydi.
