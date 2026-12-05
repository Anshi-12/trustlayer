"""Settings, read from the .env file."""

import os
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


def get(name: str, default: str = "") -> str:
    return os.getenv(name, default).strip()


def payments_enabled() -> bool:
    return get("ENABLE_TEST_PAYMENTS").lower() in {"1", "true", "yes"}
