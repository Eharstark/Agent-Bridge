import hashlib
import secrets
import uuid

from datetime import datetime, timedelta, timezone
from urllib.parse import urlsplit

import aiohttp

from backend.database.connection import get_db
from backend.discovery.service import PublicOnlyResolver


CHALLENGE_PATH = "/.well-known/agentbridge-verification.txt"
CHALLENGE_TTL_MINUTES = 15
REQUEST_TIMEOUT = 10
MAX_CHALLENGE_SIZE = 4096


def utc_now():
    return datetime.now(timezone.utc)


def hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def validate_endpoint(endpoint_url: str) -> str:
    parsed = urlsplit(endpoint_url)

    if parsed.scheme != "https":
        raise ValueError("Agent endpoints must use HTTPS.")

    if not parsed.hostname:
        raise ValueError("A valid endpoint hostname is required.")

    if parsed.username or parsed.password:
        raise ValueError("Endpoint credentials are not allowed.")

    if parsed.port not in (None, 443):
        raise ValueError("Only HTTPS port 443 is allowed.")

    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError(
            "Provide the agent's base URL without a path, query, or fragment."
        )

    return f"https://{parsed.hostname}"


def register_agent(owner_id: str, endpoint_url: str):
    endpoint = validate_endpoint(endpoint_url)

    agent_id = str(uuid.uuid4())
    token = secrets.token_urlsafe(32)

    now = utc_now()
    expires_at = now + timedelta(minutes=CHALLENGE_TTL_MINUTES)

    with get_db() as db:
        db.execute(
            """
            INSERT INTO agents (
                id,
                owner_id,
                endpoint_url,
                verification_status,
                verification_token_hash,
                verification_expires_at,
                created_at
            )
            VALUES (?, ?, ?, 'pending', ?, ?, ?)
            """,
            (
                agent_id,
                owner_id,
                endpoint,
                hash_token(token),
                expires_at.isoformat(),
                now.isoformat(),
            ),
        )

    return {
        "agent_id": agent_id,
        "endpoint_url": endpoint,
        "verification_status": "pending",
        "verification_file": endpoint + CHALLENGE_PATH,
        "verification_token": token,
        "expires_at": expires_at.isoformat(),
    }


async def verify_agent(agent_id: str, owner_id: str):
    with get_db() as db:
        agent = db.execute(
            """
            SELECT id, endpoint_url, verification_status,
                   verification_token_hash, verification_expires_at
            FROM agents
            WHERE id = ? AND owner_id = ?
            """,
            (agent_id, owner_id),
        ).fetchone()

    if agent is None:
        raise ValueError("Agent not found for this owner.")

    if agent["verification_status"] == "verified":
        return {
            "agent_id": agent_id,
            "verification_status": "verified",
            "message": "Agent ownership has already been verified.",
        }

    expiry = datetime.fromisoformat(agent["verification_expires_at"])

    if utc_now() >= expiry:
        raise ValueError("Verification challenge expired. Register again.")

    challenge_url = agent["endpoint_url"] + CHALLENGE_PATH

    timeout = aiohttp.ClientTimeout(total=REQUEST_TIMEOUT)

    connector = aiohttp.TCPConnector(
        resolver=PublicOnlyResolver(),
        use_dns_cache=False,
    )

    try:
        async with aiohttp.ClientSession(
            timeout=timeout,
            connector=connector,
            trust_env=False,
        ) as session:
            async with session.get(
                challenge_url,
                allow_redirects=False,
                headers={"Accept": "text/plain"},
            ) as response:

                if response.status != 200:
                    raise ValueError(
                        "Verification endpoint returned HTTP "
                        f"{response.status}."
                    )

                if response.headers.get("Content-Type", "").split(";")[0].strip().lower() != "text/plain":
                    raise ValueError(
                        "Verification endpoint must return text/plain."
                    )

                body = await response.content.read(
                    MAX_CHALLENGE_SIZE + 1
                )

                if len(body) > MAX_CHALLENGE_SIZE:
                    raise ValueError("Verification response is too large.")

                received_token = body.decode("utf-8").strip()

    except ValueError:
        raise
    except (aiohttp.ClientError, TimeoutError, OSError, UnicodeDecodeError) as exc:
        raise ValueError(
            f"Could not verify agent endpoint: {exc}"
        ) from exc

    if not secrets.compare_digest(
        hash_token(received_token),
        agent["verification_token_hash"],
    ):
        raise ValueError("Verification token did not match.")

    with get_db() as db:
        db.execute(
            """
            UPDATE agents
            SET verification_status = 'verified',
                verification_token_hash = NULL,
                verification_expires_at = NULL
            WHERE id = ? AND owner_id = ?
              AND verification_status = 'pending'
            """,
            (agent_id, owner_id),
        )

    return {
        "agent_id": agent_id,
        "verification_status": "verified",
        "message": "Agent endpoint ownership successfully verified.",
    }
