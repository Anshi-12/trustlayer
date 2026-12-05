import asyncio

import pytest

from trustlayer import llm, sources, truth_checker

SOURCE = "The Golden Gate Bridge opened on May 27, 1937. It cost about $35 million. Its main span is 4,200 feet long."


def run(answer, first, second):
    replies = [first, second]

    async def fake(system, user, max_tokens=0):
        return replies.pop(0)

    llm.ask_json, real = fake, llm.ask_json
    try:
        return asyncio.run(truth_checker.check_sentences(answer, SOURCE))[0]
    finally:
        llm.ask_json = real


OPENED = ["The Golden Gate Bridge opened on May 27, 1937."]


@pytest.mark.parametrize(
    "answer, first, second, expected",
    [
        ("The bridge opened in 1937.", {"verdict": "supported", "quotes": OPENED}, "supported", "supported"),
        ("The bridge opened in 1927.", {"verdict": "contradicted", "quotes": OPENED}, "contradicted", "contradicted"),
        # The AI approves a wrong year: Python's number check catches it.
        ("The bridge opened in 1927.", {"verdict": "supported", "quotes": OPENED}, "supported", "unverified"),
        # The AI invents a quote.
        ("The bridge is red.", {"verdict": "supported", "quotes": ["The bridge is painted red."]}, "supported", "unverified"),
        # The second opinion disagrees.
        ("The bridge opened in 1937.", {"verdict": "supported", "quotes": OPENED}, "unverified", "unverified"),
        # The AI skips a sentence.
        ("The bridge opened in 1937.", None, "supported", "unverified"),
    ],
)
def test_verdicts(answer, first, second, expected):
    first_reply = [{"id": 1, **first}] if first else []
    assert run(answer, first_reply, [{"id": 1, "verdict": second}]).verdict == expected


def test_private_network_links_are_refused():
    for url in ["http://127.0.0.1:8000/messages", "http://localhost/", "http://192.168.1.1/", "http://[::1]/"]:
        with pytest.raises(sources.SourceError):
            asyncio.run(sources.read_page(url))
