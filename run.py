"""Starts all four TrustLayer agents. Press Ctrl+C to stop."""

import asyncio

from trustlayer.agents import build_agents


def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    agents = build_agents()
    running = asyncio.gather(*(agent.run_async() for agent in agents))
    try:
        loop.run_until_complete(running)
    except KeyboardInterrupt:
        running.cancel()
        try:
            loop.run_until_complete(running)
        except (asyncio.CancelledError, KeyboardInterrupt):
            pass


if __name__ == "__main__":
    main()
