"""Calls to the ASI:One model."""

import json
import re

from openai import AsyncOpenAI, OpenAIError

from . import config


class ModelError(Exception):
    """The model could not be reached or gave an unusable reply."""


async def ask(system: str, user: str, max_tokens: int = 1200) -> str:
    key = config.get("ASI_ONE_API_KEY")
    if not key:
        raise ModelError("ASI_ONE_API_KEY is missing from the .env file")
    try:
        async with AsyncOpenAI(
            base_url="https://api.asi1.ai/v1", api_key=key, timeout=45, max_retries=1
        ) as client:
            reply = await client.chat.completions.create(
                model="asi1",
                temperature=0,
                max_tokens=max_tokens,
                messages=[{"role": "system", "content": system}, {"role": "user", "content": user}],
            )
    except OpenAIError as error:
        raise ModelError(f"ASI:One request failed ({type(error).__name__})") from error
    text = (reply.choices[0].message.content or "").strip() if reply.choices else ""
    if not text:
        raise ModelError("ASI:One returned an empty reply")
    return text


async def ask_json(system: str, user: str, max_tokens: int = 3000) -> list[dict]:
    """Ask for a JSON list, retrying once if the reply is not valid JSON."""
    for _ in range(2):
        text = await ask(system, user, max_tokens)
        match = re.search(r"\[\s*(?:\{.*\}\s*)?\]", text, re.S)
        try:
            data = json.loads(match[0]) if match else None
        except ValueError:
            data = None
        if isinstance(data, list):
            return [item for item in data if isinstance(item, dict)]
    raise ModelError("ASI:One did not return valid results")
