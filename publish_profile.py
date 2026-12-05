"""Sends each agent's name, handle, description, README and avatar to Agentverse.

uAgents only sends these when an agent is first connected from the inspector, so run
this after editing agent_readmes/ or the descriptions in trustlayer/agents.py.
It does the same update as the inspector's Connect button, without disconnecting.

Needs a free Agentverse API key in .env as AGENTVERSE_API_KEY
(agentverse.ai > your profile > API Keys). The agents can keep running meanwhile.
"""

import asyncio

from uagents.mailbox import AgentverseConnectRequest, register_in_agentverse
from uagents_core.registration import RegistrationRequest
from uagents_core.types import AgentEndpoint

from trustlayer import config
from trustlayer.agents import build_agents

MAILBOX = "https://agentverse.ai/v2/agents/mailbox/submit"


async def main():
    key = config.get("AGENTVERSE_API_KEY")
    if not key:
        raise SystemExit("Add AGENTVERSE_API_KEY to .env first (free at agentverse.ai > profile > API Keys).")
    request = AgentverseConnectRequest(user_token=key, agent_type="mailbox")
    for agent in build_agents(online=False):
        details = RegistrationRequest(
            address=agent.address,
            name=agent.name,
            handle=agent._handle,
            agent_type="mailbox",
            profile=agent._build_registration_profile(),
            endpoints=[AgentEndpoint(url=MAILBOX, weight=1)],
            protocols=list(agent.protocols.keys()),
            metadata=agent.metadata,
        )
        result = await register_in_agentverse(request, agent._identity, agent._prefix, agent._agentverse, details)
        print(f"{agent.name} (@{agent._handle}):", "updated" if result.success else f"FAILED: {result.detail}")


if __name__ == "__main__":
    asyncio.run(main())
