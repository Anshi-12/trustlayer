"""Creates the four agents."""

from uagents import Agent, Context, Protocol

from . import config, llm, sources, truth_checker
from .coordinator import Coordinator
from .leak_guard import leak_warnings, mask
from .messages import CheckRequest, CheckResponse, MaskRequest, MaskResponse, ShortenRequest, ShortenResponse
from .token_saver import shorten


def _make_agent(name: str, seed_name: str, port: int, readme: str, description: str, online: bool) -> Agent:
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
        "Use AI on private work: hides private details, shortens prompts and checks AI answers for hallucinations.",
        online,
    )
    guard = _make_agent(
        "TrustLayer Leak Guard", "LEAK_GUARD_SEED", 8101, "leak_guard.md",
        "Hides emails, phone numbers, API keys, card numbers and SSNs in text.", online,
    )
    saver = _make_agent(
        "TrustLayer Token Saver", "TOKEN_SAVER_SEED", 8102, "token_saver.md",
        "Shortens prompts to use fewer tokens.", online,
    )
    checker = _make_agent(
        "TrustLayer Truth Checker", "TRUTH_CHECKER_SEED", 8103, "truth_checker.md",
        "Checks each claim in an AI answer against a source.", online,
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
