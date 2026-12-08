"""Settings are read from the environment on import; tests use placeholder values."""

import os

os.environ.setdefault("TG_API_ID", "1")
os.environ.setdefault("TG_API_HASH", "test-hash")
