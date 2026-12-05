from trustlayer.leak_guard import mask, restore
from trustlayer.text_tools import pick_passages, split_sentences
from trustlayer.token_saver import shorten, shorten_question

PRIVATE = (
    "Email maya@example.com or call (408) 555-0143. SSN 123-45-6789, card 4242 4242 4242 4242, "
    "key sk-test-abcdefghijklmnop1234, password: hunter22."
)


def test_masks_every_kind_and_restores():
    (masked,), labels = mask([PRIVATE])
    for secret in ["maya@", "555-0143", "123-45", "4242", "sk-test", "hunter22"]:
        assert secret not in masked
    assert len(labels) == 6
    assert restore(masked, labels) == PRIVATE


def test_same_value_gets_same_label_across_texts():
    masked, labels = mask(["a@b.com", "write to a@b.com and c@d.com"])
    assert masked == ["[EMAIL_1]", "write to [EMAIL_1] and [EMAIL_2]"]


def test_existing_label_text_is_not_reused():
    (masked,), labels = mask(["[EMAIL_1] a@b.com"])
    assert masked == "[EMAIL_1] [EMAIL_2]"


def test_ordinary_numbers_are_left_alone():
    text = "The bridge opened in 1937, is 8,981 feet long and cost $35 million in 1933-1937."
    assert mask([text]) == ([text], {})


def test_promised_example():
    text, tips = shorten_question(
        "Hi! I was hoping you could please help me out by writing a short summary of the article below. "
        "I want the summary to be short, around 100 words, and please make sure that it is not too long. "
        "Thank you so much!"
    )
    assert text == "Summarize the article below in about 100 words."
    assert tips


def test_keeps_meaning():
    for q in [
        "What is the capital of France?",
        "Can you explain why the sky is not green?",
        "Please list 3 causes, but do not mention money.",
        'Please translate "please be very quiet" into Spanish.',
        "Hello, can you email [EMAIL_1] the 2024 report?",
        "Is this essay too long?",
    ]:
        short, _ = shorten_question(q)
        print(repr(short))
        for must in ["not", "3", '"please be very quiet"', "[EMAIL_1]", "2024", "too long"]:
            if must in q:
                assert must in short


def test_leaves_real_questions_alone():
    for q in [
        "What kind of dog is this?",
        "How can you tell if milk is bad?",
        "When will you open?",
        "List just the names.",
        "How do I please my boss?",
        "Did this actually happen?",
        "Do you like this song?",
        "Is it like a cat or more like a dog?",
        "What does it look like?",
    ]:
        assert shorten_question(q) == (q, [])
    assert shorten_question("So what is a prime number?")[0] == "What is a prime number?"


def test_cuts_spoken_filler():
    q = ("So, quick question. Like, okay, so how do I reset my router, you know? "
         "It is like too slow, right? I hope you get it.")
    short, tips = shorten_question(q)
    assert short == "How do I reset my router? It is too slow?"
    assert any("spoken filler" in t for t in tips)
    # A number or "not" still blocks any rewrite that would lose it.
    keep = "So, quick question. Like, why is port 8080 not open, you know?"
    short, _ = shorten_question(keep)
    assert "8080" in short and "not" in short


def test_source_trimming():
    filler = " ".join(f"Gardening tip {i} says to water plants early." for i in range(600))
    source = filler + " The refund window is 45 days. " + filler
    assert "45 days" in shorten("What is the refund window?", source)["source"]
    assert shorten("Summarize this", source)["source"] == source


def test_sentences():
    assert split_sentences("1. Dr. Lee won. It was 3.5 km.\n- Done") == ["Dr. Lee won.", "It was 3.5 km.", "Done"]
    assert split_sentences("It closes at 8 p.m. on weekdays. It opens at 9 a.m. Monday.") == [
        "It closes at 8 p.m. on weekdays.", "It opens at 9 a.m.", "Monday."
    ]
