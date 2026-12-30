
import asyncio
import ipaddress
import json
import socket
from urllib.parse import urlparse, urlunparse

import aiohttp

from backend.discovery.schemas import (
    AgentDiscoveryRequest,
    AgentDiscoveryResponse,
    AgentCapability,
)


class PublicOnlyResolver(aiohttp.abc.AbstractResolver):
    """
    Resolves hostnames and returns only globally routable IP addresses.
    Validation and connection use the same resolved IP records.
    """

    async def resolve(self, host, port=0, family=socket.AF_INET):
        loop = asyncio.get_running_loop()

        try:
            addresses = await loop.getaddrinfo(
                host,
                port,
                family=family,
                type=socket.SOCK_STREAM,
            )
        except OSError as exc:
            raise OSError("Unable to resolve agent hostname.") from exc

        if not addresses:
            raise OSError("Agent hostname has no resolved addresses.")

        results = []

        for address in addresses:
            address_family, socktype, proto, _, sockaddr = address
            ip_address = ipaddress.ip_address(sockaddr[0])

            if not ip_address.is_global:
                raise OSError(
                    "Private or non-public IP addresses are blocked."
                )

            results.append({
                "hostname": host,
                "host": str(ip_address),
                "port": port,
                "family": address_family,
                "proto": proto,
                "flags": 0,
            })

        return results

    async def close(self):
        pass


class AgentDiscoveryService:

    TIMEOUT = 10.0
    MAX_RESPONSE_SIZE = 65536

    @staticmethod
    def _build_metadata_url(url: str) -> str:
        parsed = urlparse(str(url))

        if parsed.scheme != "https":
            raise ValueError("Only HTTPS agent URLs are allowed.")

        if not parsed.hostname or parsed.username or parsed.password:
            raise ValueError("Invalid agent URL.")

        try:
            if parsed.port not in (None, 443):
                raise ValueError("Non-standard ports are not allowed.")
        except ValueError as exc:
            raise ValueError("Invalid agent URL port.") from exc

        return urlunparse((
            parsed.scheme,
            parsed.netloc,
            "/.well-known/agent.json",
            "",
            "",
            "",
        ))

    async def discover(
        self,
        request: AgentDiscoveryRequest,
    ) -> AgentDiscoveryResponse:

        metadata_url = self._build_metadata_url(str(request.url))

        timeout = aiohttp.ClientTimeout(total=self.TIMEOUT)

        connector = aiohttp.TCPConnector(
            resolver=PublicOnlyResolver(),
            use_dns_cache=False,
        )

        try:
            async with aiohttp.ClientSession(
                connector=connector,
                timeout=timeout,
                trust_env=False,
            ) as session:

                async with session.get(
                    metadata_url,
                    headers={"Accept": "application/json"},
                    allow_redirects=False,
                ) as response:

                    if 300 <= response.status < 400:
                        raise ValueError(
                            "Agent metadata redirects are not allowed."
                        )

                    response.raise_for_status()


                    content_type = response.headers.get(
                        "Content-Type", ""
                    ).lower()

                    if "application/json" not in content_type:
                        raise ValueError(
                            "Metadata endpoint did not return JSON."
                        )

                    if (
                        response.content_length is not None
                        and response.content_length > self.MAX_RESPONSE_SIZE
                    ):
                        raise ValueError(
                            "Metadata response exceeds 64 KB."
                        )

                    body = await response.content.read(
                        self.MAX_RESPONSE_SIZE + 1
                    )

                    if len(body) > self.MAX_RESPONSE_SIZE:
                        raise ValueError(
                            "Metadata response exceeds 64 KB."
                        )

                    metadata = json.loads(body)

        except aiohttp.ClientError as exc:
            raise ValueError(
                f"Unable to retrieve agent metadata: {exc}"
            ) from exc

        except (json.JSONDecodeError, UnicodeDecodeError) as exc:
            raise ValueError(
                "Agent metadata contains invalid JSON."
            ) from exc

        if not isinstance(metadata, dict):
            raise ValueError("Agent metadata must be a JSON object.")

        raw_capabilities = metadata.get("capabilities", [])

        if not isinstance(raw_capabilities, list):
            raise ValueError("Capabilities must be a list.")

        capabilities = []

        for item in raw_capabilities:
            if isinstance(item, str):
                capabilities.append(
                    AgentCapability(name=item)
                )

            elif isinstance(item, dict) and isinstance(
                item.get("name"), str
            ):
                capabilities.append(
                    AgentCapability(
                        name=item["name"],
                        description=item.get("description"),
                    )
                )

        return AgentDiscoveryResponse(
            url=str(request.url),
            discovered=True,
            agent_name=metadata.get("name"),
            description=metadata.get("description"),
            capabilities=capabilities,
            metadata_source=metadata_url,
        )
