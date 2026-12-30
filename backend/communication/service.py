
import asyncio
import json
from urllib.parse import urlparse, urlunparse

import aiohttp

from backend.discovery.service import PublicOnlyResolver
from backend.communication.schemas import (
    AgentTaskRequest,
    AgentTaskResponse,
)


class AgentCommunicationService:

    TIMEOUT = 15
    MAX_RESPONSE_SIZE = 65536

    @staticmethod
    def _build_task_url(url: str, endpoint: str) -> str:
        parsed = urlparse(str(url))

        if (
            parsed.scheme != "https"
            or not parsed.hostname
            or parsed.username
            or parsed.password
            or parsed.query
            or parsed.fragment
            or parsed.path not in ("", "/")
        ):
            raise ValueError("Invalid agent endpoint URL.")

        try:
            if parsed.port not in (None, 443):
                raise ValueError("Non-standard ports are not allowed.")
        except ValueError as exc:
            raise ValueError("Invalid agent URL port.") from exc

        return urlunparse((
            "https",
            parsed.netloc,
            endpoint,
            "",
            "",
            "",
        ))

    async def _post_json(self, session, url, payload):
        async with session.post(
            url,
            json=payload,
            headers={"Accept": "application/json"},
            allow_redirects=False,
        ) as response:

            if 300 <= response.status < 400:
                raise ValueError("Agent task redirects are not allowed.")

            response.raise_for_status()

            content_type = response.headers.get(
                "Content-Type", ""
            ).lower()

            if "application/json" not in content_type:
                raise ValueError("Agent returned a non-JSON response.")

            if (
                response.content_length is not None
                and response.content_length > self.MAX_RESPONSE_SIZE
            ):
                raise ValueError("Agent response exceeds 64 KB.")

            body = await response.content.read(
                self.MAX_RESPONSE_SIZE + 1
            )

            if len(body) > self.MAX_RESPONSE_SIZE:
                raise ValueError("Agent response exceeds 64 KB.")

            try:
                result = json.loads(body)
            except (json.JSONDecodeError, UnicodeDecodeError) as exc:
                raise ValueError("Agent returned invalid JSON.") from exc

            if not isinstance(result, dict):
                raise ValueError("Agent response must be a JSON object.")

            return result

    async def execute(
        self,
        request: AgentTaskRequest,
    ) -> AgentTaskResponse:

        research_url = self._build_task_url(
            str(request.research_agent_url),
            "/tasks/research",
        )

        summarizer_url = self._build_task_url(
            str(request.summarizer_agent_url),
            "/tasks/summarize",
        )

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

                # First: request research material.
                research_result = await self._post_json(
                    session,
                    research_url,
                    {"topic": request.topic},
                )

                if (
                    research_result.get("status") != "completed"
                    or not isinstance(research_result.get("research"), str)
                    or not research_result["research"].strip()
                ):
                    raise ValueError(
                        "Research Agent returned an invalid task result."
                    )

                # Second: send the research material for summarization.
                summary_result = await self._post_json(
                    session,
                    summarizer_url,
                    {"text": research_result["research"]},
                )

                if (
                    summary_result.get("status") != "completed"
                    or not isinstance(summary_result.get("summary"), str)
                    or not summary_result["summary"].strip()
                ):
                    raise ValueError(
                        "Summarization Agent returned an invalid task result."
                    )

                return AgentTaskResponse(
                    topic=request.topic,
                    research=research_result["research"],
                    summary=summary_result["summary"],
                    status="completed",
                    research_agent=research_result.get(
                        "agent", "Research Agent"
                    ),
                    summarization_agent=summary_result.get(
                        "agent", "Summarization Agent"
                    ),
                )

        except aiohttp.ClientError as exc:
            raise ValueError(
                f"Agent communication failed: {exc}"
            ) from exc

        except (asyncio.TimeoutError, OSError) as exc:
            raise ValueError(
                "Unable to communicate with the requested agent."
            ) from exc
