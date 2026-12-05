"""Finds private details with patterns only. No AI model sees the text here."""

import hashlib
import re

import httpx

SECRET_PATTERNS = [
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    r"\b(?:sk|pk|rk)[-_][A-Za-z0-9_-]{16,}",
    r"\b(?:AKIA|ASIA)[A-Z0-9]{16}\b",
    r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}",
    r"\bgithub_pat_[A-Za-z0-9_]{20,}",
    r"\bAIza[A-Za-z0-9_-]{30,}",
    r"\bxox[abprs]-[A-Za-z0-9-]{10,}",
    r"\beyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{5,}",
]
# "password: hunter2" and "my api key is abc123": only the value is masked.
NAMED_SECRET = re.compile(
    r"\b(?:api[ _-]?key|access[ _-]?token|secret(?:[ _-]?key)?|password|passwd)"
    r"\s*(?:[:=]|\bis\b)\s*[\"']?([^\s\"',;]{4,})",
    re.I,
)
EMAIL = re.compile(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b")
CARD = re.compile(r"(?<![\d.])\d(?:[ -]?\d){12,18}(?!\d)")
SSN = re.compile(r"(?<![\d-])(?!000|666|9)\d{3}[- ](?!00)\d{2}[- ](?!0000)\d{4}(?![\d-])")
NAMED_SSN = re.compile(r"\b(?:ssn|social security(?: number)?)\D{0,8}(\d{9})\b", re.I)
PHONE = re.compile(
    r"(?<![\d.])(?:"
    r"(?:\+?1[ .-]?)?(?:\([2-9]\d{2}\) ?|[2-9]\d{2}[ .-])\d{3}[ .-]\d{4}"
    r"|[2-9]\d{2}[2-9]\d{6}"
    r"|\+\d{1,3}(?:[ .-]?\d){7,12}"
    r")(?!\d)"
)
LABEL = re.compile(r"\[(?:SECRET|EMAIL|CARD|SSN|PHONE)_\d+\]")


def passes_luhn(number: str) -> bool:
    digits = [int(d) for d in number if d.isdigit()][::-1]
    total = sum(digits[0::2]) + sum(sum(divmod(2 * d, 10)) for d in digits[1::2])
    return total % 10 == 0


def mask(texts: list[str], passwords: set[str] | None = None) -> tuple[list[str], dict[str, str]]:
    """Replace private details with labels, reusing one label per distinct value.

    Labels of values that followed the word "password" are added to `passwords`.
    """
    passwords = set() if passwords is None else passwords
    taken = set(LABEL.findall("\n".join(texts)))
    labels: dict[str, str] = {}
    by_value: dict[tuple[str, str], str] = {}

    def label_for(kind: str, value: str) -> str:
        if (kind, value) not in by_value:
            number = 1
            while f"[{kind}_{number}]" in taken:
                number += 1
            label = f"[{kind}_{number}]"
            taken.add(label)
            labels[label] = value
            by_value[(kind, value)] = label
        return by_value[(kind, value)]

    def whole(kind, check=lambda value: True):
        return lambda m: label_for(kind, m[0]) if check(m[0]) else m[0]

    def value_only(kind):
        def replace(m):
            if LABEL.match(m[1]):
                return m[0]
            # Keep sentence punctuation outside the label.
            value = m[1].rstrip(".!?)")
            if not value:
                return m[0]
            start = m.start(1) - m.start(0)
            label = label_for(kind, value)
            if "pass" in m[0][:start].lower():
                passwords.add(label)
            return m[0][:start] + label + m[0][start + len(value):]
        return replace

    def mask_one(text: str) -> str:
        for pattern in SECRET_PATTERNS:
            text = re.sub(pattern, whole("SECRET"), text, flags=re.S)
        text = NAMED_SECRET.sub(value_only("SECRET"), text)
        text = EMAIL.sub(whole("EMAIL"), text)
        text = CARD.sub(whole("CARD", passes_luhn), text)
        text = NAMED_SSN.sub(value_only("SSN"), text)
        text = SSN.sub(whole("SSN"), text)
        return PHONE.sub(whole("PHONE"), text)

    return [mask_one(text) for text in texts], labels


def restore(text: str, labels: dict[str, str]) -> str:
    return LABEL.sub(lambda m: labels.get(m[0], m[0]), text)


KEY_TYPES = [
    (r"^(?:sk|pk|rk)_(?:live|test)_", "Stripe key"),
    (r"^sk-ant-", "Anthropic API key"),
    (r"^sk-", "OpenAI-style API key"),
    (r"^(?:AKIA|ASIA)", "AWS access key"),
    (r"^(?:gh[pousr]_|github_pat_)", "GitHub token"),
    (r"^AIza", "Google API key"),
    (r"^xox", "Slack token"),
    (r"^eyJ", "login token"),
    (r"PRIVATE KEY", "private key"),
]


async def breach_count(password: str) -> int | None:
    """How often a password appears in known data breaches (Have I Been Pwned).

    Only the first 5 characters of the password's SHA-1 hash are sent, never the password.
    """
    digest = hashlib.sha1(password.encode()).hexdigest().upper()
    try:
        async with httpx.AsyncClient(timeout=8, headers={"User-Agent": "TrustLayerBot/1.0", "Add-Padding": "true"}) as client:
            reply = (await client.get(f"https://api.pwnedpasswords.com/range/{digest[:5]}")).raise_for_status()
    except httpx.HTTPError:
        return None
    for line in reply.text.splitlines():
        suffix, _, count = line.partition(":")
        if suffix == digest[5:]:
            return int(count)
    return 0


async def leak_warnings(labels: dict[str, str], passwords: set[str]) -> list[str]:
    """Plain advice for each leaked secret. The warnings never include the secrets."""
    warnings = []
    for label, value in labels.items():
        if label.startswith("[SECRET"):
            if label in passwords:
                found = await breach_count(value)
                breached = f" It also appears in {found:,} known data breaches." if found else ""
                warnings.append(f"Your password {label} was hidden from the AI, but it's still in this chat.{breached} "
                                "Change it now, everywhere you use it.")
            else:
                kind = next((name for pattern, name in KEY_TYPES if re.search(pattern, value)), "secret key")
                warnings.append(f"Your {kind} {label} was hidden from the AI, but it's still in this chat. "
                                "Cancel it on the provider's website and create a new one.")
        elif label.startswith("[CARD"):
            warnings.append(f"Your card number {label} was hidden from the AI. If you shared it anywhere you "
                            "don't trust, contact your bank.")
        elif label.startswith("[SSN"):
            warnings.append(f"Your Social Security number {label} was hidden from the AI. Avoid sharing it with "
                            "AI tools, and watch your credit for anything unusual.")
    return warnings
