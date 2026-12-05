"""ASI:One interactive cards. Every message also works as plain text."""

import json

from uagents_core.contrib.protocols.chat import ChatMessage, EndSessionContent, MetadataContent, TextContent

MAX_CARD_BYTES = 64_000
BADGES = {"supported": "success", "contradicted": "danger", "unverified": "warning"}


def text_message(text: str, end: bool = False) -> ChatMessage:
    return ChatMessage(content=[TextContent(text)] + ([EndSessionContent()] if end else []))


def card_message(text: str, title: str, children: list[dict]) -> ChatMessage:
    payload = json.dumps({"root": {"type": "section", "title": title, "children": children}})
    if len(payload.encode()) > MAX_CARD_BYTES:
        return text_message(text)
    return ChatMessage(content=[
        TextContent(text),
        MetadataContent({
            "card_protocol_version": "1",
            "requires_card_interaction": "true",
            "card_kind": "custom",
            "card_payload": payload,
            "preferred_drawer_width_px": "540",
        }),
    ])


def _text(value: str, style: str = "body") -> dict:
    return {"type": "text", "value": value, "style": style}


def _buttons(run_id: str, *buttons: tuple[str, str]) -> dict:
    """The first button is the main one."""
    return {"type": "group", "direction": "row", "gap": 8, "children": [
        {"type": "button", "label": label, "primary": i == 0,
         "action": {"selection": {"action": action, "run": run_id}}}
        for i, (label, action) in enumerate(buttons)
    ]}


def start_card(text: str, run_id: str = "", question: str = "", agent: str = "") -> ChatMessage:
    keep = " Leave blank to keep the current one, or type none to remove it." if run_id else ""
    fields = [
        {"name": "question", "label": "Your question or task",
         "description": "Not needed if you only want an answer checked."},
        {"name": "source", "label": "Source to check against (text or a web link)", "description": keep.strip()},
        {"name": "answer", "label": "Already have an AI answer? Paste it to check it",
         "description": "Optional." + keep},
        {"name": "agent", "label": "Or ask another agent (its name, @handle or address)",
         "description": "Optional. I'll ask it for you and check its answer."},
    ]
    if question:
        fields[0]["default"] = question
    if agent:
        fields[3]["default"] = agent
    children = [
        {"type": "input", "kind": "text", "multiline": True, "required": False,
         **{k: v for k, v in field.items() if v}}
        for field in fields
    ]
    return card_message(text, "TrustLayer", children + [_buttons(run_id, ("Continue", "submit_request"))])


def review_card(text: str, run, masked: list[str]) -> ChatMessage:
    checking = bool(run.given_answer)
    children = [{"type": "heading", "value": "Private details", "level": 3}]
    if masked:
        children += [
            {"type": "badge", "label": f"{len(masked)} hidden", "variant": "success"},
            _text(", ".join(masked)),
        ]
    else:
        children.append(_text("None found. Names and street addresses are not detected."))
    for warning in run.warnings:
        children += [{"type": "badge", "label": "Leaked", "variant": "danger"}, _text(warning)]
    if run.target_name:
        children += [{"type": "heading", "value": "Ask another agent", "level": 3},
                     _text(f"Will ask: {run.target_name}"), _text(run.target, "muted")]
    if not checking:
        children += [
            {"type": "heading", "value": "Prompt", "level": 3},
            _text(f"About {run.tokens_before} tokens before, {run.tokens_after} after", "emphasis"),
        ]
        if run.prompt != run.question:
            children.append(_text(f"Before: {run.question}", "muted"))
        children.append(_text(f"Will send: {run.prompt}"))
        children += [_text(f"Tip: {tip}", "muted") for tip in run.tips]
    main = "Check safe version" if checking else "Send safe version"
    children.append(_buttons(
        run.id, (main, "send_safe_version"), ("Edit", "edit_request"), ("Cancel", "cancel_request")
    ))
    return card_message(text, "Review before sending", children)


def results_card(text: str, run, status: str, show, buttons: list[tuple[str, str]]) -> ChatMessage:
    items = []
    for result in run.results:
        body = [_text(result.reason, "muted")]
        for quote, where in zip(result.quotes, result.sources):
            body += [_text(f"“{show(quote)}”"), _text(f"From: {where}", "muted")]
        items.append({
            "label": show(result.sentence),
            "children": body,
            "badge": {"label": result.verdict.capitalize(), "variant": BADGES[result.verdict]},
            "default_open": result.verdict == "contradicted",
        })
    children = [{"type": "heading", "value": status, "level": 3}, _text(run.evidence_name, "muted")]
    if items:
        children.append({"type": "accordion", "items": items})
    return card_message(text, "Results", children + [_buttons(run.id, *buttons)])
