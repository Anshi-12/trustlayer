"""Shortens a prompt with a fixed rulebook.

No AI is used, so nothing leaves this computer before the user approves it,
and saving tokens never costs tokens.
"""

import re

from .leak_guard import LABEL
from .text_tools import count_tokens, keywords, pick_passages

MAX_SOURCE_TOKENS = 1500

# (pattern, replacement, tip)
GREETING = "Skip greetings and thanks. They don't change the answer."
DIRECT = 'Start with the task, such as "Summarize" or "List".'
WORDY = "Use one short word instead of a long phrase."
REPEAT = "You gave the length more than once. Once is enough."
DUPLICATE = "You repeated a sentence. Say it once."
SPOKEN = 'Cut spoken filler such as "like", "okay, so" and "I hope you get it".'
TRIMMED = "Share only the part of a document that relates to your question."

# Polite openers are only removed at the start of a sentence or after a comma.
START = r"(?:^|(?<=[.!?,] )|(?<=\band )|(?<=\bbut ))"

RULES = [
    # Spoken filler, common in voice-typed prompts. Whole filler sentences first.
    (r"(?:^|(?<=[.!?] ))(?:(?:so|okay|ok|well),? )*(?:quick question|i hope (?:you get it|that makes sense|this makes sense)"
     r"|that(?:'s| is) (?:what i want|all)(?: for now)?|does that make sense|you know what i mean|i want to ask)"
     r"\s*[.!?,]?\s*", "", SPOKEN),
    (START + r"(?:(?:so|okay|ok|well|um+|uh+|alright|like|also|i mean|you know),\s+)+", "", SPOKEN),
    (r"(?:^|(?<=[.!?] ))(?:so|like|and so)\s+(?=(?:what|how|if|when|where|why|this|that|i|my)\b)", "", SPOKEN),
    (r",\s*(?:like|you know|i mean)(?=[,.!?])", "", SPOKEN),
    (r"(?<=, )like\s+", "", SPOKEN),
    (r"(?:(?<=\bis )|(?<=\bare )|(?<=\bwas )|(?<=\bwere ))like\s+(?=(?:too|so|super|totally)\b)", "", SPOKEN),
    (r",\s*right(?=\?)", "", SPOKEN),
    (r",?\s+(?:or something(?: like that)?|or stuff|and stuff)(?=[,.!?])", "", SPOKEN),
    (r",?\s+and everything(?: else)?(?=[,.!?])", "", SPOKEN),
    (r"^\s*(?:hi|hello|hey|good (?:morning|afternoon|evening))(?: there)?\b[ ,!.]*", "", GREETING),
    (r"(?:^|(?<=[.!?]))\s*(?:thank you|thanks)(?: (?:so|very) much| a lot| in advance)*\s*[.!]*\s*(?=$|[A-Z])", " ", GREETING),
    (r"\b(?:i was (?:hoping|wondering) (?:if )?|i would (?:really )?(?:like|appreciate it if) )"
     r"(?:you (?:could|can|would|to) )?(?:please )?(?:help me (?:out )?(?:by |with |to )?)?", "", DIRECT),
    (START + r"(?:could|can|would|will) you (?:please |kindly )?(?:help me (?:out )?(?:by |with |to )?)?", "", DIRECT),
    (START + r"(?:i (?:want|need) you to|please help me(?: to)?|please|kindly)\s+", "", DIRECT),
    (r"\b(?:writ(?:e|ing)|giv(?:e|ing)(?: me)?|creat(?:e|ing)) (?:me )?a (?:short |brief |quick )?summary of\b", "summarize", DIRECT),
    (r"\bin order to\b", "to", WORDY),
    (r"\bdue to the fact that\b", "because", WORDY),
    (r"\bat this point in time\b", "now", WORDY),
    (r"\b(?:basically|really|very)\s+", "", WORDY),
]

# A sentence made only of these words talks about length and nothing else.
LENGTH_WORDS = set(
    "i want need would like the a an it its is be to should must please make sure that not too "
    "very so long short brief concise summary answer response around about approximately roughly "
    "under than less more words word and keep you your in at most".split()
)
LENGTH = re.compile(
    r"\b(around|about|approximately|roughly|under|at most|less than|no more than)?\s*(\d+) words?\b", re.I
)
NEGATION = re.compile(r"\b(?:not|no|never|without|except|unless|only|don't|doesn't|won't|can't|cannot|avoid)\b", re.I)
WHOLE_SOURCE = re.compile(
    r"summar|overview|main (?:idea|point)|key (?:idea|point)|takeaway|tl;?dr|review|translat|rewrite|proofread|"
    r"paraphras|edit\b|\ball\b|\bevery\b|whole|entire|how many",
    re.I,
)
PROTECTED = re.compile(r"```.*?```|`[^`]+`|\"[^\"]+\"|“[^”]+”", re.S)


def _details(text: str) -> tuple:
    text_without_labels = LABEL.sub(" ", text)
    return (
        set(LABEL.findall(text)),
        set(re.findall(r"\d+(?:[.,]\d+)*", text_without_labels)),
        sorted(w.lower() for w in NEGATION.findall(text)),
    )


def shorten_question(question: str) -> tuple[str, list[str]]:
    original = question.strip()
    tips: list[str] = []

    # Quoted text and code stay exactly as written.
    kept: list[str] = []

    def protect(match):
        kept.append(match[0])
        return f"\x00{len(kept) - 1}\x00"

    text = PROTECTED.sub(protect, original)

    # Fold sentences that only describe length into one instruction.
    sentences = re.split(r"(?<=[.!?])\s+", text)
    about_length, others = [], []
    for s in sentences:
        words = re.findall(r"[a-z']+", s.lower())
        is_length = bool(words) and "\x00" not in s and set(words) <= LENGTH_WORDS and (
            LENGTH.search(s) or {"long", "short", "brief", "concise"} & set(words)
        )
        (about_length if is_length else others).append(s)
    lengths = {m[2] for s in sentences for m in LENGTH.finditer(s)}
    baseline, suffix = original, ""
    if about_length and others and len(lengths) == 1:
        match = next(m for s in sentences for m in LENGTH.finditer(s))
        limit = (match[1] or "about").lower()
        limit = {"around": "about", "approximately": "about", "roughly": "about"}.get(limit, limit)
        text = " ".join(others)
        # Length sentences may hold words like "not too long"; the number itself is kept.
        baseline = " ".join(others) + f" {match[2]}"
        if not LENGTH.search(text):
            suffix = f" in {limit} {match[2]} words"
        tips.append(REPEAT)

    for pattern, replacement, tip in RULES:
        text, changed = re.subn(pattern, replacement, text, flags=re.I)
        if changed and tip not in tips:
            tips.append(tip)

    seen, unique = set(), []
    for s in re.split(r"(?<=[.!?])\s+", text.strip()):
        key = re.sub(r"\W+", " ", s.lower()).strip()
        if key and key in seen and "\x00" not in s:
            if DUPLICATE not in tips:
                tips.append(DUPLICATE)
            continue
        seen.add(key)
        unique.append(s)
    text = re.sub(r"[ \t]{2,}", " ", " ".join(unique)).strip()

    # "Could you explain X?" became an instruction, so it no longer needs a question mark.
    if re.match(r"(?:could|can|would|will) you\b", re.sub(RULES[0][0], "", original, flags=re.I), re.I):
        text = re.sub(r"^([^.!?]*)\?", r"\1.", text)

    if suffix:
        end = text[-1] if text[-1:] in ".!?" else "."
        text = text.rstrip(".!? ") + suffix + end
    text = re.sub(r"(^|[.!?]\s+)([a-z])", lambda m: m[1] + m[2].upper(), text)
    text = re.sub("\x00(\\d+)\x00", lambda m: kept[int(m[1])], text)

    # Safety check: if a number, label or word like "not" went missing, undo everything.
    lost_detail = _details(baseline) != _details(text)
    lost_meaning = not keywords(text)
    if lost_detail or lost_meaning or count_tokens(text) >= count_tokens(original):
        return original, []
    return text, tips


def shorten(question: str, source: str) -> dict:
    short_question, tips = shorten_question(question)
    short_source = source
    if source and keywords(question) and not WHOLE_SOURCE.search(question):
        short_source = pick_passages(source, question, MAX_SOURCE_TOKENS)
        if short_source != source:
            tips.append(TRIMMED)
    return {
        "question": short_question,
        "source": short_source,
        "tokens_before": count_tokens(question) + count_tokens(source),
        "tokens_after": count_tokens(short_question) + count_tokens(short_source),
        "tips": tips,
    }
