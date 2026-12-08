# Xavfsizlik siyosati

Bu loyiha xususiy (proprietary). Zaiflik topsangiz, uni ochiq issue'da e'lon qilmang: loyiha egasiga
to'g'ridan-to'g'ri xabar bering (GitHub: @menarzullayev).

## Maxfiy ma'lumotlar

- Telegram API kalitlari, sessiya fayllari (`*.session`), `.env` va sops bilan shifrlanmagan qiymatlar
  repozitoriyaga kirmasligi kerak. `.env.example` faqat nomlarni saqlaydi.
- Monitoring kalitlari (`HC_PING_KEY`, `SENTRY_DSN`) ham faqat muhit o'zgaruvchisi orqali beriladi.
- Sentry hodisalari `scrub` funksiyasidan o'tadi: foydalanuvchi ma'lumotlari va bot tokenlari olib tashlanadi.
- Kalit sizib chiqsa, darhol Telegram (my.telegram.org), Sentry va Healthchecks'da bekor qiling.

## Tarmoq

- `/health`, `/ready`, `/metrics` endpointlari faqat `127.0.0.1` da tinglaydi. Tashqariga ochmang.
- Dashboard (`mod_dashboard`) ham faqat localhost'da ishlaydi.

## Qo'llab-quvvatlanadigan versiyalar

Faqat `main` tarmog'idagi oxirgi versiya qo'llab-quvvatlanadi.
