"""Reads web pages the user links to, and searches Wikipedia."""

import asyncio
import ipaddress
import re
import socket
from urllib.parse import urljoin, urlsplit

import httpx
from bs4 import BeautifulSoup

from . import config
from .leak_guard import LABEL
from .text_tools import keywords

MAX_BYTES = 2_000_000
WIKIPEDIA = "https://en.wikipedia.org/w/api.php"
_one_at_a_time = asyncio.Semaphore(1)  # Wikipedia's limit for this API


class SourceError(Exception):
    """The source could not be read. The message is safe to show the user."""


def is_url(text: str) -> bool:
    return bool(re.fullmatch(r"https?://\S+", text.strip()))


async def _require_public(url: str) -> None:
    """Stop links from reaching this computer or its local network."""
    parts = urlsplit(url)
    if parts.scheme not in {"http", "https"} or not parts.hostname:
        raise SourceError("That link isn't a normal web address.")
    try:
        found = await asyncio.get_running_loop().getaddrinfo(
            parts.hostname, parts.port or 443, type=socket.SOCK_STREAM
        )
    except (OSError, ValueError) as error:
        raise SourceError("I couldn't find that website.") from error
    if not all(ipaddress.ip_address(item[4][0].split("%")[0]).is_global for item in found):
        raise SourceError("That link points to a private network, so I can't open it.")


async def read_page(url: str) -> str:
    try:
        async with httpx.AsyncClient(headers={"User-Agent": user_agent()}, timeout=15) as client:
            for _ in range(5):
                await _require_public(url)
                async with client.stream("GET", url) as response:
                    if response.is_redirect:
                        url = urljoin(url, response.headers["location"])
                        continue
                    if response.status_code in (401, 403, 429):
                        raise SourceError("That website blocks automated readers. Please paste the text instead.")
                    if response.status_code != 200:
                        raise SourceError(f"That page returned an error ({response.status_code}).")
                    kind = response.headers.get("content-type", "")
                    if not kind.startswith(("text/html", "text/plain", "application/xhtml")):
                        raise SourceError("I can only read web pages. Please paste the text instead.")
                    body = b""
                    async for chunk in response.aiter_bytes():
                        body += chunk
                        if len(body) > MAX_BYTES:
                            raise SourceError("That page is too large. Please paste the part you need.")
                    if kind.startswith("text/plain"):
                        return body.decode("utf-8", "replace")
                    return _page_text(body)
    except httpx.HTTPError as error:
        raise SourceError("I couldn't open that page. Please paste the text instead.") from error
    raise SourceError("That link redirects too many times.")


def _page_text(html: bytes) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript", "svg"]):
        tag.decompose()
    blocks = (soup.find("article") or soup.find("main") or soup).find_all(
        ["h1", "h2", "h3", "p", "li", "td", "th", "pre", "blockquote"]
    )
    lines = [" ".join(b.get_text(" ").split()) for b in blocks if not b.find(["p", "li"])]
    text = "\n".join(line for line in lines if line)
    if len(text) < 40:
        raise SourceError("I couldn't find readable text on that page. Please paste it instead.")
    return text


def user_agent() -> str:
    """Many sites, including Wikipedia, require automated readers to share a contact link."""
    contact = config.get("PROJECT_URL")
    return f"TrustLayerBot/1.0 (+{contact})" if is_url(contact) else "TrustLayerBot/1.0"


def wikipedia_enabled() -> bool:
    """Wikipedia's policy requires apps to share a contact link, so it's off without one."""
    return is_url(config.get("PROJECT_URL"))


async def search_wikipedia(query: str) -> tuple[str, str]:
    """Return (text, names of the articles). Masked labels are never searched for."""
    if not wikipedia_enabled():
        raise SourceError("Wikipedia checking is off. Please add a source.")
    agent = f"TrustLayerBot/1.0 ({config.get('PROJECT_URL')}) httpx/{httpx.__version__}"
    terms = list(dict.fromkeys(keywords(LABEL.sub(" ", query))))[:12]
    if not terms:
        return "", ""
    try:
        async with _one_at_a_time, httpx.AsyncClient(headers={"User-Agent": agent}, timeout=15) as client:
            titles: list[str] = []
            # Long searches can match nothing, so try again with fewer words.
            for size in (len(terms), 5, 3):
                params = {"action": "query", "list": "search", "srsearch": " ".join(terms[:size]),
                          "srlimit": 2, "format": "json"}
                reply = (await client.get(WIKIPEDIA, params=params)).raise_for_status()
                titles = [r["title"] for r in reply.json()["query"]["search"]]
                if titles:
                    break
            texts = []
            for title in titles:
                params = {"action": "query", "prop": "extracts", "explaintext": 1, "titles": title,
                          "redirects": 1, "format": "json"}
                reply = (await client.get(WIKIPEDIA, params=params)).raise_for_status()
                texts += [p.get("extract", "") for p in reply.json()["query"]["pages"].values()]
    except (httpx.HTTPError, KeyError, ValueError) as error:
        raise SourceError("Wikipedia couldn't be reached.") from error
    return "\n\n".join(texts), ", ".join(titles)
