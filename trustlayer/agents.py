"""Creates the four agents."""

from uagents import Agent, Context, Protocol

from . import config, llm, sources, truth_checker
from .coordinator import Coordinator
from .leak_guard import leak_warnings, mask
from .messages import CheckRequest, CheckResponse, MaskRequest, MaskResponse, ShortenRequest, ShortenResponse
from .token_saver import shorten


AVATARS = "https://raw.githubusercontent.com/Anshi-12/trustlayer/main/assets/avatars"


def _make_agent(name: str, seed_name: str, port: int, readme: str, description: str, online: bool,
                handle: str, avatar: str) -> Agent:
    seed = config.get(seed_name)
    if not seed:
        raise SystemExit(f"{seed_name} is missing. Run: python setup_env.py")
    agent = Agent(
        name=name,
        seed=seed,
        port=port,
        mailbox=online,
        description=description,
        readme_path=str(config.ROOT / "agent_readmes" / readme),
        handle=handle,
        avatar_url=f"{AVATARS}/{avatar}.png",
        handle_messages_concurrently=True,
        mark_inactive_on_shutdown=online,
    )
    # uAgents normally serves recent messages to anyone on the same Wi-Fi at /messages.
    # Those messages can hold private details, so don't record them.
    agent._message_history = None
    return agent


def build_agents(online: bool = True) -> list[Agent]:
    """Return [coordinator, leak guard, token saver, truth checker].

    With online=False nothing is registered or published, which is what the tests use.
    """
    coordinator = _make_agent(
        "TrustLayer", "COORDINATOR_SEED", 8100, "coordinator.md",
        "AI fact checker and hallucination detector. Verifies facts in AI answers with sources, hides personal "
        "information (PII redaction), detects leaked API keys and passwords, and shortens prompts to reduce tokens.",
        online, "trustlayer", "trustlayer",
    )
    guard = _make_agent(
        "TrustLayer Leak Guard", "LEAK_GUARD_SEED", 8101, "leak_guard.md",
        "PII redaction and API key leak detection: hides emails, phone numbers, card numbers, SSNs, API keys and "
        "passwords, and checks passwords against known data breaches. Part of TrustLayer.",
        online, "trustlayer-guard", "leak_guard",
    )
    saver = _make_agent(
        "TrustLayer Token Saver", "TOKEN_SAVER_SEED", 8102, "token_saver.md",
        "Prompt optimizer: shortens prompts and trims long documents to reduce tokens and LLM cost without "
        "changing the meaning. Part of TrustLayer.",
        online, "trustlayer-tokens", "token_saver",
    )
    checker = _make_agent(
        "TrustLayer Truth Checker", "TRUTH_CHECKER_SEED", 8103, "truth_checker.md",
        "AI fact checking and hallucination detection: checks every sentence of an AI answer against web search, "
        "live data or your source, with quotes. Part of TrustLayer.",
        online, "trustlayer-truth", "truth_checker",
    )

    guard_protocol = Protocol(name="TrustLayerLeakGuard", version="1.0.0")

    @guard_protocol.on_message(MaskRequest, replies=MaskResponse)
    async def on_mask(ctx: Context, sender: str, msg: MaskRequest):
        passwords: set[str] = set()
        texts, labels = mask(msg.texts, passwords)
        warnings = await leak_warnings(labels, passwords)
        await ctx.send(sender, MaskResponse(texts=texts, labels=labels, warnings=warnings))

    saver_protocol = Protocol(name="TrustLayerTokenSaver", version="1.0.0")

    @saver_protocol.on_message(ShortenRequest, replies=ShortenResponse)
    async def on_shorten(ctx: Context, sender: str, msg: ShortenRequest):
        await ctx.send(sender, ShortenResponse(**shorten(msg.question, msg.source)))

    checker_protocol = Protocol(name="TrustLayerTruthChecker", version="1.0.0")

    @checker_protocol.on_message(CheckRequest, replies=CheckResponse)
    async def on_check(ctx: Context, sender: str, msg: CheckRequest):
        try:
            results, evidence, name = await truth_checker.check(msg.question, msg.answer, msg.source)
            reply = CheckResponse(results=results, evidence=evidence, evidence_name=name, error="")
        except (llm.ModelError, sources.SourceError) as error:
            reply = CheckResponse(results=[], evidence="", evidence_name="", error=str(error))
        await ctx.send(sender, reply)

    guard.include(guard_protocol, publish_manifest=online)
    saver.include(saver_protocol, publish_manifest=online)
    checker.include(checker_protocol, publish_manifest=online)
    for protocol in Coordinator(guard.address, saver.address, checker.address).protocols():
        coordinator.include(protocol, publish_manifest=online)
    return [coordinator, guard, saver, checker]
