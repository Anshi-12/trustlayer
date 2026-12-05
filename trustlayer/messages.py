"""Messages the TrustLayer agents send to each other."""

from uagents import Model


class MaskRequest(Model):
    texts: list[str]


class MaskResponse(Model):
    texts: list[str]
    labels: dict[str, str]  # label -> original value, e.g. "[EMAIL_1]" -> "a@b.com"
    warnings: list[str]  # what to do about leaked secrets; never contains the secrets


class ShortenRequest(Model):
    question: str
    source: str


class ShortenResponse(Model):
    question: str
    source: str
    tokens_before: int
    tokens_after: int
    tips: list[str]


class CheckRequest(Model):
    question: str
    answer: str
    source: str  # empty means "search for evidence"


class ClaimResult(Model):
    sentence: str
    verdict: str  # supported | contradicted | unverified
    quotes: list[str]
    sources: list[str]  # where each quote came from
    reason: str


class CheckResponse(Model):
    results: list[ClaimResult]
    evidence: str
    evidence_name: str
    error: str
