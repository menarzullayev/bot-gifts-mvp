# Moderation bot operator messages (en, fallback). Keys must match the uz bundle.
startup = 🤖 Moderation | group='{ $title }' (id={ $chat_id }) | account=@{ $username } | DRY_RUN={ $dry_run } | admins={ $admins }
check-ok = ✅ Check OK — connection, group and admins loaded. (exiting)
listening = 👂 Listening started. Stop: Ctrl+C
admin-protected = ⚪ admin protected: { $user } | { $reason } (passed)
tag-dry-run = 🟡[DRY]
tag-enforce = 🔴[ENFORCE]
new-member = 🆕new-member
user-id = id{ $id }
verdict = { $tag } { $reason }{ $new } | { $user } | { $detail }
action-dry-run = → (dry-run: no action taken)
action-done = → ✅ message deleted + user banned
action-failed = → ❌ action failed: { $error }
suspect-unconfirmed = 🟠 suspicious, not confirmed: { $labels } ({ $cloud })
cloud-none = cloud unavailable
cloud-clean = cloud clean
message-error = on_message error: { $error }
reason-drugs = DRUGS(text)
reason-nsfw = NSFW(18+)
reason-nsfw-cloud = NSFW(cloud)
detail-drugs = words={ $matches }
detail-nsfw = labels={ $labels } score={ $score }
detail-cloud = sexual={ $sexual }
