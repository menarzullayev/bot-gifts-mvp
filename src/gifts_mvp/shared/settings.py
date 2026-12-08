"""Telegram settings from the environment (config.py is not in git; see .env.example)."""

import os


def _required(name: str) -> str:
    value = os.getenv(name)
    if not value:
        raise RuntimeError(f"{name} is not set (see .env.example)")
    return value


API_ID = int(_required("TG_API_ID"))
API_HASH = _required("TG_API_HASH")
SESSION_NAME = os.getenv("TG_SESSION_NAME", "gift_research")
WORKDIR = os.getenv("GIFTS_WORKDIR", os.getcwd())
