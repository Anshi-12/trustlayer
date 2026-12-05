"""Finds evidence for checking answers: web search, live weather, and other agents.

Evidence is a list of blocks: (name, link, text). In messages between agents the
blocks are joined into one text with a "[[Source: name | link]]" line before each.
"""

import re

import httpx

from . import config
from .leak_guard import LABEL
from .sources import SourceError, search_wikipedia, wikipedia_enabled
from .text_tools import pick_passages

TAVILY = "https://api.tavily.com/search"
AGENT_SEARCH = "https://agentverse.ai/v1/search/agents"
HEADERS = {"User-Agent": "TrustLayerBot/1.0"}
HEADER = re.compile(r"^\[\[Source: (.*?) \| (.*?)\]\]$", re.M)
ADDRESS = re.compile(r"\bagent1q[0-9a-z]{50,70}\b")
MAX_TOKENS = 4000

Block = tuple[str, str, str]


def _clean(value: str) -> str:
    """Titles from the web can contain the characters the header uses."""
    return " ".join(re.sub(r"[|\[\]]", " - ", value).split()).strip(" -") or "Untitled"


def join_blocks(blocks: list[Block]) -> str:
    return "\n\n".join(f"[[Source: {_clean(name)} | {link.strip()}]]\n{text}" for name, link, text in blocks)


def split_blocks(text: str) -> list[Block]:
    """The reverse of join_blocks. Text without headers is the user's own source."""
    parts = HEADER.split(text)
    if len(parts) == 1:
        return [("Your source", "", text)] if text.strip() else []
    return [(parts[i], parts[i + 1], parts[i + 2].strip()) for i in range(1, len(parts), 3)]


def web_search_enabled() -> bool:
    return config.get("TAVILY_API_KEY").startswith("tvly-")


def can_search() -> bool:
    return web_search_enabled() or wikipedia_enabled()


# ---------- Web search (Tavily) ----------

async def web_search(query: str) -> list[Block]:
    """Tavily returns passages copied from real pages, so quotes can be checked against them."""
    query = " ".join(LABEL.sub(" ", query).split())[:380]
    if not query:
        return []
    body = {"query": query, "search_depth": "basic", "max_results": 5, "chunks_per_source": 3}
    headers = {**HEADERS, "Authorization": f"Bearer {config.get('TAVILY_API_KEY')}"}
    try:
        async with httpx.AsyncClient(timeout=30) as client:
            reply = (await client.post(TAVILY, json=body, headers=headers)).raise_for_status()
            results = reply.json().get("results", [])
    except (httpx.HTTPError, ValueError) as error:
        raise SourceError("Web search isn't working right now. Please add a source instead.") from error
    blocks = []
    for result in results:
        text = re.sub(r"\s*\[\.\.\.\]\s*", "\n", str(result.get("content") or "")).strip()
        if text:
            blocks.append((str(result.get("title") or result.get("url")), str(result.get("url") or ""), text))
    return blocks


# ---------- Live weather (Open-Meteo, free, no key) ----------

WEATHER_WORDS = re.compile(
    r"\b(?:weather|temperature|forecast|rain(?:ing|y)?|snow(?:ing|y)?|sunny|cloudy|overcast|humid(?:ity)?|"
    r"wind(?:y)?|storm(?:y)?|foggy|degrees)\b|°",
    re.I,
)
PLACE = re.compile(r"\b(?:in|at|for|near)\s+([A-Z][\w.'-]*(?:[ ,]+[A-Z][\w.'-]*){0,3})")
NOT_PLACES = {"Today", "Tomorrow", "Celsius", "Fahrenheit", "Monday", "Tuesday", "Wednesday", "Thursday",
              "Friday", "Saturday", "Sunday", "The", "This", "Degrees"}
CONDITIONS = {
    0: "clear sky (sunny)", 1: "mainly clear (mostly sunny)", 2: "partly cloudy", 3: "overcast (cloudy)",
    45: "fog", 48: "fog", 51: "light drizzle", 53: "drizzle", 55: "heavy drizzle", 56: "freezing drizzle",
    57: "freezing drizzle", 61: "light rain", 63: "rain", 65: "heavy rain", 66: "freezing rain",
    67: "freezing rain", 71: "light snow", 73: "snow", 75: "heavy snow", 77: "snow grains",
    80: "light rain showers", 81: "rain showers", 82: "heavy rain showers", 85: "snow showers",
    86: "heavy snow showers", 95: "thunderstorm", 96: "thunderstorm with hail", 99: "thunderstorm with hail",
}


def find_place(text: str) -> str:
    for match in PLACE.finditer(LABEL.sub(" ", text)):
        words = [w for w in re.split(r"[ ,]+", match[1]) if w not in NOT_PLACES]
        if words:
            return " ".join(words)
    return ""


def _f(celsius: float) -> float:
    return round(celsius * 9 / 5 + 32, 1)


def _temps(celsius: float) -> str:
    return f"{round(celsius)}°C ({round(celsius * 9 / 5 + 32)}°F)"


async def live_weather(question: str, answer: str) -> list[Block]:
    if not WEATHER_WORDS.search(f"{question} {answer}"):
        return []
    place = find_place(question) or find_place(answer)
    if not place:
        return []
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=15) as client:
            found = (await client.get("https://geocoding-api.open-meteo.com/v1/search",
                                      params={"name": place, "count": 1, "language": "en"})).raise_for_status()
            spots = found.json().get("results") or []
            if not spots:
                return []
            spot = spots[0]
            params = {
                "latitude": spot["latitude"], "longitude": spot["longitude"], "timezone": "auto", "forecast_days": 3,
                "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,precipitation",
                "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max",
            }
            data = (await client.get("https://api.open-meteo.com/v1/forecast", params=params)).raise_for_status().json()
    except (httpx.HTTPError, ValueError, KeyError):
        return []  # web search can still cover it
    name = ", ".join(p for p in (spot.get("name"), spot.get("admin1"), spot.get("country")) if p)
    now, daily = data["current"], data["daily"]
    lines = [
        f"Current weather in {name} at {now['time'].replace('T', ' ')} local time:",
        f"Conditions: {CONDITIONS.get(now['weather_code'], 'unknown')}.",
        f"Temperature: {_temps(now['temperature_2m'])}.",
        f"Humidity: {now['relative_humidity_2m']}%.",
        f"Wind: {round(now['wind_speed_10m'])} km/h ({round(now['wind_speed_10m'] / 1.609)} mph).",
        f"Precipitation now: {now['precipitation']} mm.",
        # Exact readings, so precise answers from other agents can be matched too.
        f"Exact readings now: temperature {now['temperature_2m']}°C ({_f(now['temperature_2m'])}°F), "
        f"feels like {now['apparent_temperature']}°C ({_f(now['apparent_temperature'])}°F), "
        f"humidity {now['relative_humidity_2m']}%, wind {now['wind_speed_10m']} km/h ({round(now['wind_speed_10m'] / 1.609, 1)} mph).",
    ]
    for i, day in enumerate(["Today", "Tomorrow", "The day after tomorrow"]):
        lines.append(
            f"{day} ({daily['time'][i]}) in {name}: {CONDITIONS.get(daily['weather_code'][i], 'unknown')}, "
            f"high {_temps(daily['temperature_2m_max'][i])}, low {_temps(daily['temperature_2m_min'][i])}, "
            f"{daily['precipitation_probability_max'][i]}% chance of rain."
        )
    return [(f"Open-Meteo live weather for {name}", "https://open-meteo.com", "\n".join(lines))]


# ---------- Putting it together ----------

async def gather(question: str, answer: str, source: str) -> list[Block]:
    """Your source if you gave one; otherwise live data, then web search, then Wikipedia."""
    if source:
        blocks = split_blocks(source)
    else:
        blocks = await live_weather(question, answer)
        query = question or answer
        if web_search_enabled():
            blocks += await web_search(query)
        elif wikipedia_enabled():
            text, titles = await search_wikipedia(query)
            if text:
                blocks.append((f"Wikipedia: {titles}", "https://en.wikipedia.org", text))
    # Keep the most relevant parts of each block within the size limit.
    budget = MAX_TOKENS // max(len(blocks), 1)
    focus = f"{question} {answer}"
    return [(name, link, pick_passages(text, focus, budget)) for name, link, text in blocks if text.strip()]


# ---------- Other agents ----------

async def find_agent(target: str) -> tuple[str, str]:
    """Return (address, name) for an agent address, @handle or name on Agentverse."""
    target = target.strip()
    if match := ADDRESS.fullmatch(target):
        return match[0], target[:12] + "…"
    wanted = target.lstrip("@").lower()
    try:
        async with httpx.AsyncClient(headers=HEADERS, timeout=20) as client:
            reply = await client.post(AGENT_SEARCH, json={"search_text": target.lstrip("@"), "limit": 10})
            agents = reply.raise_for_status().json().get("agents", [])
    except (httpx.HTTPError, ValueError) as error:
        raise SourceError("I couldn't search Agentverse. Please use the agent's address instead.") from error
    chat_agents = [a for a in agents if a.get("status") == "active" and "AgentChatProtocol" in str(a.get("protocols"))]
    for agent in chat_agents:
        if wanted in {str(agent.get("handle") or "").lower(), str(agent.get("name") or "").lower()}:
            return agent["address"], agent["name"]
    if not chat_agents:
        raise SourceError(f"I couldn't find an active agent called {target} on Agentverse.")
    options = "\n".join(f"- {a['name']}: {a['address']}" for a in chat_agents[:3])
    raise SourceError(
        f"I'm not sure which agent you mean by {target}. Here are the closest matches; "
        f"ask again using one of these addresses:\n{options}"
    )
