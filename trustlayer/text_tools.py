"""Token counting, sentence splitting and picking relevant passages."""

import math
import re
from collections import Counter
from functools import lru_cache

STOPWORDS = set(
    "a an and are as at be been but by can could did do does for from had has have how i if in "
    "into is it its me my of on or our please should so tell than that the their them then there "
    "these they this those to was we were what when where which who why will with would you your "
    "about explain describe give".split()
)


@lru_cache(maxsize=1)
def _encoding():
    try:
        import tiktoken

        return tiktoken.get_encoding("cl100k_base")
    except Exception:  # no internet on first use
        return None


def count_tokens(text: str) -> int:
    """An estimate: ASI:One may split text slightly differently."""
    encoding = _encoding()
    if encoding:
        return len(encoding.encode(text, disallowed_special=()))
    return math.ceil(len(text) / 4)


def keywords(text: str) -> list[str]:
    words = re.findall(r"[a-z0-9]+", text.lower())
    return [w for w in words if w not in STOPWORDS and (len(w) > 1 or w.isdigit())]


_ABBREVIATION = re.compile(
    r"(?:\b(?:Dr|Mr|Mrs|Ms|Prof|St|Jr|Sr|vs|etc|No|Inc|Ltd|Co|e\.g|i\.e)|\b[A-Z])\.$"
)


def split_sentences(text: str) -> list[str]:
    sentences = []
    for line in text.splitlines():
        line = re.sub(r"^\s*(?:[-*•#>]+|\d+[.)])\s+", "", line).strip()
        current = ""
        # A new sentence starts with a capital letter or number, so "8 p.m. on weekdays" stays whole.
        for part in re.split(r"(?<=[.!?])\s+(?=[\"'“(\[]?[A-Z0-9])", line):
            current = f"{current} {part}".strip()
            if not _ABBREVIATION.search(current):
                sentences.append(current)
                current = ""
        if current:
            sentences.append(current)
    return [s for s in sentences if re.search(r"\w", s)]


def _stem(word: str) -> str:
    """Rough word root, so "open" also finds "opened" and "opening"."""
    for ending in ("ing", "ed", "es", "s"):
        if len(word) > len(ending) + 3 and word.endswith(ending):
            return word[: -len(ending)]
    return word


def pick_passages(text: str, query: str, max_tokens: int) -> str:
    """Return the parts of `text` most related to `query`, in their original order."""
    if count_tokens(text) <= max_tokens:
        return text
    chunks, current = [], []
    for sentence in split_sentences(text):
        current.append(sentence)
        if sum(len(s.split()) for s in current) >= 80:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))

    counts = [Counter(map(_stem, keywords(chunk))) for chunk in chunks]
    wanted = {_stem(w) for w in keywords(query)}
    rarity = {
        w: math.log(1 + len(chunks) / (1 + sum(w in c for c in counts))) for w in wanted
    }
    scores = [sum(rarity[w] * min(c[w], 3) for w in wanted) for c in counts]
    chosen, used = [], 0
    for i in sorted(range(len(chunks)), key=lambda i: (-scores[i], i)):
        size = count_tokens(chunks[i])
        if used + size <= max_tokens:
            chosen.append(i)
            used += size
    return "\n\n".join(chunks[i] for i in sorted(chosen))
