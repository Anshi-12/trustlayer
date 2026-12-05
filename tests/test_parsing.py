import asyncio

from trustlayer import evidence
from trustlayer.coordinator import parse_message
from trustlayer.leak_guard import leak_warnings, mask


def test_ask_another_agent():
    data = parse_message("Ask Weather Agent: What's the weather in Paris?")
    assert data["question"] == "What's the weather in Paris?" and data["agent"] == "Weather Agent"
    data = parse_message("@agent1qxyz Ask @weather-bot: Is it raining?")
    assert data["agent"] == "@weather-bot"


def test_typed_fields_and_commands():
    data = parse_message("Question: When?\nSource: A page.\nAnswer: In 1990.")
    assert (data["question"], data["source"], data["answer"]) == ("When?", "A page.", "In 1990.")
    assert parse_message("send")["action"] == "send_safe_version"
    assert parse_message("hi")["action"] == "start"
    assert parse_message('{"action": "fix_answer", "run": "tl_1"}')["action"] == "fix_answer"


def test_finds_the_place_in_weather_questions():
    assert evidence.find_place("What's the weather in San Jose today?") == "San Jose"
    assert evidence.find_place("Will it rain tomorrow in Paris, France?") == "Paris France"
    assert evidence.find_place("Is it sunny today?") == ""


def test_source_blocks_round_trip():
    blocks = [("Site A", "https://a.example", "Fact one."), ("Site B", "", "Fact two.")]
    assert evidence.split_blocks(evidence.join_blocks(blocks)) == blocks
    assert evidence.split_blocks("plain text") == [("Your source", "", "plain text")]


def test_leak_warnings_never_contain_the_secret():
    passwords = set()
    _, labels = mask(["key ghp_abcdefghijklmnopqrstuvwxyz123456"], passwords)
    warnings = asyncio.run(leak_warnings(labels, passwords))
    assert "GitHub token" in warnings[0] and "ghp_" not in warnings[0]
