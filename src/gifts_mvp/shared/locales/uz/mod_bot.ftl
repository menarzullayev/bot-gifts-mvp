# Moderatsiya boti operator xabarlari (uz). Kalit nomlari en bilan bir xil bo'lishi shart.
startup = 🤖 Moderatsiya | guruh='{ $title }' (id={ $chat_id }) | akkaunt=@{ $username } | DRY_RUN={ $dry_run } | adminlar={ $admins }
check-ok = ✅ Tekshiruv OK — ulanish, guruh va adminlar yuklandi. (chiqildi)
listening = 👂 Tinglash boshlandi. To'xtatish: Ctrl+C
admin-protected = ⚪ admin himoyada: { $user } | { $reason } (o'tkazildi)
tag-dry-run = 🟡[DRY]
tag-enforce = 🔴[ENFORCE]
new-member = 🆕yangi-a'zo
user-id = id{ $id }
verdict = { $tag } { $reason }{ $new } | { $user } | { $detail }
action-dry-run = → (dry-run: harakat qilinmadi)
action-done = → ✅ xabar o'chirildi + foydalanuvchi ban qilindi
action-failed = → ❌ harakat xatosi: { $error }
suspect-unconfirmed = 🟠 shubhali, tasdiqlanmadi: { $labels } ({ $cloud })
cloud-none = cloud yo'q
cloud-clean = cloud toza
message-error = on_message xato: { $error }
reason-drugs = NARKOTIK(matn)
reason-nsfw = NSFW(18+)
reason-nsfw-cloud = NSFW(cloud)
detail-drugs = so'zlar={ $matches }
detail-nsfw = labels={ $labels } score={ $score }
detail-cloud = sexual={ $sexual }
