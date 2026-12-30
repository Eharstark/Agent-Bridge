import unittest

from backend.discovery.schemas import (
    AgentDiscoveryResponse,
    AgentCapability,
)
from backend.compatibility.service import AgentCompatibilityService


class TestAgentCompatibility(unittest.TestCase):

    def setUp(self):
        self.service = AgentCompatibilityService()

    def test_compatible_agents(self):
        source = AgentDiscoveryResponse(
            url="https://agent-a.com",
            discovered=True,
            agent_name="Agent A",
            capabilities=[
                AgentCapability(name="search"),
                AgentCapability(name="summarize"),
            ],
        )

        target = AgentDiscoveryResponse(
            url="https://agent-b.com",
            discovered=True,
            agent_name="Agent B",
            capabilities=[
                AgentCapability(name="search"),
                AgentCapability(name="translate"),
            ],
        )

        result = self.service.check_compatibility(
            source, target
        )

        self.assertTrue(result.compatible)
        self.assertEqual(result.score, 100.0)

    def test_incompatible_agents(self):
        source = AgentDiscoveryResponse(
            url="https://agent-a.com",
            discovered=True,
            capabilities=[
                AgentCapability(name="search"),
            ],
        )

        target = AgentDiscoveryResponse(
            url="https://agent-b.com",
            discovered=True,
            capabilities=[
                AgentCapability(name="translate"),
            ],
        )

        result = self.service.check_compatibility(
            source, target
        )

        self.assertFalse(result.compatible)
        self.assertEqual(result.score, 50.0)

    def test_undiscovered_agent(self):
        source = AgentDiscoveryResponse(
            url="https://agent-a.com",
            discovered=True,
            capabilities=[
                AgentCapability(name="search"),
            ],
        )

        target = AgentDiscoveryResponse(
            url="https://agent-b.com",
            discovered=False,
            capabilities=[],
        )

        result = self.service.check_compatibility(
            source, target
        )

        self.assertFalse(result.compatible)
        self.assertEqual(result.score, 0.0)


if __name__ == "__main__":
    unittest.main()
