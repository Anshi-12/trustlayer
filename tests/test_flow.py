"""Runs all four agents together, offline, with a fake AI model."""

import asyncio
import json

from uagents import Agent, Context
from uagents_core.contrib.protocols.chat import ChatAcknowledgement, ChatMessage, MetadataContent, TextContent

from trustlayer import llm
from trustlayer.agents import build_agents

SOURCE = "The Golden Gate Bridge opened on May 27, 1937. It cost about $35 million."
QUOTE = "The Golden Gate Bridge opened on May 27, 1937."


def card(message: ChatMessage) -> dict | None:
    for item in message.content:
        if isinstance(item, MetadataContent):
            return json.loads(item.metadata["card_payload"])
    return None


def run_id(message: ChatMessage) -> str:
    return json.dumps(card(message)).split('"run": "')[1].split('"')[0]


def test_whole_workflow(monkeypatch):
    sent_to_ai = []
    answers = ["The Golden Gate Bridge opened in 1927. Questions go to [EMAIL_1].",
               "The Golden Gate Bridge opened in 1937."]
    checks = [
        [{"id": 1, "verdict": "contradicted", "quotes": [QUOTE]}, {"id": 2, "verdict": "unverified", "quotes": []}],
        [{"id": 1, "verdict": "contradicted"}],
        [{"id": 1, "verdict": "supported", "quotes": [QUOTE]}],
        [{"id": 1, "verdict": "supported"}],
    ]

    async def fake_ask(system, user, max_tokens=0):
        sent_to_ai.append(user)
        return answers.pop(0)

    async def fake_ask_json(system, user, max_tokens=0):
        sent_to_ai.append(user)
        return checks.pop(0)

    monkeypatch.setattr(llm, "ask", fake_ask)
    monkeypatch.setattr(llm, "ask_json", fake_ask_json)

    async def scenario():
        agents = build_agents(online=False)
        coordinator = agents[0]
        user = Agent(name="test user", seed="trustlayer test user seed 1", port=8199)
        stranger = Agent(name="stranger", seed="trustlayer test stranger seed 1", port=8198)
        inbox = {user.address: asyncio.Queue(), stranger.address: asyncio.Queue()}

        for agent in (user, stranger):
            @agent.on_message(ChatMessage)
            async def collect(ctx: Context, sender: str, msg: ChatMessage):
                await inbox[ctx.agent.address].put(msg)

            @agent.on_message(ChatAcknowledgement)
            async def ignore(ctx: Context, sender: str, msg: ChatAcknowledgement):
                pass

        # Start message handling only: no web servers and no registration.
        everyone = agents + [user, stranger]
        for agent in everyone:
            agent.setup()

        chats = {who.address: who._build_context() for who in (user, stranger)}  # one chat session each

        async def say(text, who=user):
            await chats[who.address].send(coordinator.address, ChatMessage(content=[TextContent(text)]))
            return await asyncio.wait_for(inbox[who.address].get(), 10)

        try:
            hello = await say("hi")
            assert card(hello)["root"]["title"] == "TrustLayer"

            review = await say(
                "Hi! Could you please tell me when the bridge opened? Email me at maya@example.com.\n"
                f"Source: {SOURCE}"
            )
            assert card(review)["root"]["title"] == "Review before sending"
            assert "[EMAIL_1]" in review.text() and "maya@" not in review.text()
            run = run_id(review)

            # Someone else can't use this request.
            assert "has ended" in (await say(json.dumps({"action": "send_safe_version", "run": run}), stranger)).text()

            results = await say(json.dumps({"action": "send_safe_version", "run": run}))
            assert "Needs fixing: 0 of 2" in results.text()
            assert "maya@example.com" in results.text()  # shown to the user, restored locally

            fixed = await say("fix")
            assert "Verified: 1 of 1" in fixed.text()

            done = await say(json.dumps({"action": "finish", "run": run}))
            assert "deleted" in done.text()
            assert "has ended" in (await say("send")).text()
        finally:
            tasks = [a._message_queue_task for a in everyone] + [a._dispenser_task for a in everyone]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

        # The private email never reached the AI model.
        assert sent_to_ai and not any("maya@" in text for text in sent_to_ai)

    asyncio.run(scenario())


def test_asking_another_agent(monkeypatch):
    """TrustLayer asks a stand-in agent, which only ever sees the safe version."""
    checks = [
        [{"id": 1, "verdict": "contradicted", "quotes": ["Paris is cloudy all day today."]}],
        [{"id": 1, "verdict": "contradicted"}],
    ]

    async def fake_ask_json(system, user, max_tokens=0):
        return checks.pop(0)

    monkeypatch.setattr(llm, "ask_json", fake_ask_json)

    async def scenario():
        agents = build_agents(online=False)
        coordinator = agents[0]
        user = Agent(name="test user", seed="trustlayer test user seed 2", port=8197)
        other = Agent(name="weather stand-in", seed="trustlayer stand-in weather seed", port=8196)
        inbox, heard = asyncio.Queue(), []

        @user.on_message(ChatMessage)
        async def collect(ctx: Context, sender: str, msg: ChatMessage):
            await inbox.put(msg)

        @user.on_message(ChatAcknowledgement)
        async def ignore(ctx: Context, sender: str, msg: ChatAcknowledgement):
            pass

        @other.on_message(ChatMessage)
        async def answer(ctx: Context, sender: str, msg: ChatMessage):
            heard.append(msg.text())
            await ctx.send(sender, ChatAcknowledgement(acknowledged_msg_id=msg.msg_id))
            await ctx.send(sender, ChatMessage(content=[TextContent("It is sunny in Paris today.")]))

        @other.on_message(ChatAcknowledgement)
        async def other_ack(ctx: Context, sender: str, msg: ChatAcknowledgement):
            pass

        everyone = agents + [user, other]
        for agent in everyone:
            agent.setup()
        chat = user._build_context()

        async def say(text):
            await chat.send(coordinator.address, ChatMessage(content=[TextContent(text)]))
            return await asyncio.wait_for(inbox.get(), 10)

        try:
            review = await say(
                f"Ask {other.address}: Hi! Is it sunny in Paris today? My key is sk-test-abcdefghijklmnop1234\n"
                "Source: Paris is cloudy all day today."
            )
            assert "Will ask" in review.text() and "Cancel it" in review.text()
            results = await say("send")
            assert "Answer from" in results.text() and "Needs fixing: 0 of 1" in results.text()
            assert heard and "sk-test" not in heard[0] and "[SECRET_1]" in heard[0]
        finally:
            tasks = [a._message_queue_task for a in everyone] + [a._dispenser_task for a in everyone]
            for task in tasks:
                task.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)

    asyncio.run(scenario())
