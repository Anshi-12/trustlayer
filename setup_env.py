"""Creates .env with a unique secret seed for each agent."""

import re
import secrets
from pathlib import Path

root = Path(__file__).parent
env = root / ".env"
if env.exists():
    print(".env already exists, so nothing was changed.")
else:
    template = (root / ".env.example").read_text(encoding="utf-8")
    text = re.sub(r"(_SEED=)$", lambda m: m[1] + secrets.token_hex(24), template, flags=re.M)
    env.write_text(text, encoding="utf-8")
    print("Created .env. Open it and add your ASI_ONE_API_KEY.")
