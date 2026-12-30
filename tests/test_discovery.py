
import asyncio
import json
import socket
import unittest
from unittest.mock import patch, AsyncMock

from backend.discovery.schemas import AgentDiscoveryRequest
from backend.discovery.service import (
    AgentDiscoveryService,
    PublicOnlyResolver,
)


class FakeContent:

    def __init__(self, body):
        self.body = body

    async def read(self, size=-1):
        return self.body[:size]


class FakeResponse:

    def __init__(self, body, content_type="application/json",
                 status=200):
        self.status = status
        self.headers = {"Content-Type": content_type}
        self.content_length = len(body)
        self.content = FakeContent(body)

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    def raise_for_status(self):
        pass


class FakeSession:

    def __init__(self, response):
        self.response = response

    async def __aenter__(self):
        return self

    async def __aexit__(self, *args):
        pass

    def get(self, *args, **kwargs):
        return self.response


class TestAgentDiscovery(unittest.IsolatedAsyncioTestCase):

    async def _discover_with_mock_response(self, response):

        with patch(
            "backend.discovery.service.aiohttp.ClientSession",
            return_value=FakeSession(response),
        ):
            service = AgentDiscoveryService()

            return await service.discover(
                AgentDiscoveryRequest(
                    url="https://example.com"
                )
            )

    async def test_successful_discovery(self):

        metadata = {
            "name": "Demo Agent",
            "description": "A test agent for AGENTBRIDGE",
            "capabilities": [
                "search",
                {
                    "name": "summarize",
                    "description": "Summarizes documents",
                },
            ],
        }

        response = FakeResponse(
            json.dumps(metadata).encode()
        )

        result = await self._discover_with_mock_response(response)

        self.assertTrue(result.discovered)
        self.assertEqual(result.agent_name, "Demo Agent")
        self.assertEqual(len(result.capabilities), 2)
        self.assertEqual(result.capabilities[0].name, "search")

    async def test_private_ip_is_rejected(self):

        private_dns = [
            (
                socket.AF_INET,
                socket.SOCK_STREAM,
                6,
                "",
                ("127.0.0.1", 443),
            )
        ]

        loop = asyncio.get_running_loop()

        with patch.object(
            loop,
            "getaddrinfo",
            new=AsyncMock(return_value=private_dns),
        ):
            resolver = PublicOnlyResolver()

            with self.assertRaises(OSError):
                await resolver.resolve(
                    "example.com",
                    443,
                )

    async def test_invalid_json_metadata(self):

        response = FakeResponse(b"{invalid json")

        with self.assertRaisesRegex(
            ValueError,
            "invalid JSON",
        ):
            await self._discover_with_mock_response(response)

    async def test_non_json_response(self):

        response = FakeResponse(
            b"<html>Not an agent</html>",
            content_type="text/html",
        )

        with self.assertRaisesRegex(
            ValueError,
            "did not return JSON",
        ):
            await self._discover_with_mock_response(response)

    async def test_redirect_is_rejected(self):

        response = FakeResponse(
            b'{"message":"redirect"}',
            status=302,
        )

        with self.assertRaisesRegex(
            ValueError,
            "redirects are not allowed",
        ):
            await self._discover_with_mock_response(response)

    async def test_oversized_response_is_rejected(self):

        response = FakeResponse(b"a" * 65537)

        with self.assertRaisesRegex(
            ValueError,
            "64 KB",
        ):
            await self._discover_with_mock_response(response)


if __name__ == "__main__":
    unittest.main()

