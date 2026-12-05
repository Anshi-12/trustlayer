"""Starts all four TrustLayer agents. Press Ctrl+C to stop."""

import asyncio
import os

from trustlayer.agents import build_agents


def main():
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    agents = build_agents()
    try:
        loop.run_until_complete(asyncio.gather(*(agent.run_async() for agent in agents)))
    except KeyboardInterrupt:
        # Four agents shutting down at once in one process trips over each other,
        # and nothing is saved to disk, so exit straight away.
        print("\nTrustLayer stopped.")
        os._exit(0)


if __name__ == "__main__":
    main()
