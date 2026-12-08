# Сообщения оператора модерационного бота (ru). Ключи должны совпадать с uz и en.
startup = 🤖 Модерация | группа='{ $title }' (id={ $chat_id }) | аккаунт=@{ $username } | DRY_RUN={ $dry_run } | админы={ $admins }
check-ok = ✅ Проверка OK — подключение, группа и админы загружены. (выход)
listening = 👂 Прослушивание начато. Остановка: Ctrl+C
admin-protected = ⚪ админ под защитой: { $user } | { $reason } (пропущено)
tag-dry-run = 🟡[DRY]
tag-enforce = 🔴[ENFORCE]
new-member = 🆕новый-участник
user-id = id{ $id }
verdict = { $tag } { $reason }{ $new } | { $user } | { $detail }
action-dry-run = → (dry-run: действие не выполнено)
action-done = → ✅ сообщение удалено + пользователь заблокирован
action-failed = → ❌ ошибка действия: { $error }
suspect-unconfirmed = 🟠 подозрительно, не подтверждено: { $labels } ({ $cloud })
cloud-none = облако недоступно
cloud-clean = облако: чисто
message-error = ошибка on_message: { $error }
reason-drugs = НАРКОТИКИ(текст)
reason-nsfw = NSFW(18+)
reason-nsfw-cloud = NSFW(облако)
detail-drugs = слова={ $matches }
detail-nsfw = метки={ $labels } score={ $score }
detail-cloud = sexual={ $sexual }
