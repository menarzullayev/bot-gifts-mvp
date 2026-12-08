# Secrets

Real values are encrypted with sops + age into `secrets/*.sops.yaml` (`.sops.yaml` holds the shared public recipient).
The private key never enters the repository, a chat or a log. Names used: `TG_API_ID`, `TG_API_HASH`,
`HC_PING_KEY`, `SENTRY_DSN`. Session files stay outside the repository.

No secret is committed: `gifts-mvp.sops.yaml` is an empty template until the owner encrypts it.
