import hashlib
import secrets
import uuid
from datetime import datetime, timezone

from backend.database.connection import get_db


def utc_now():
    return datetime.now(timezone.utc).isoformat()


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(api_key.encode("utf-8")).hexdigest()


def register_owner(email: str):
    email = email.strip().lower()

    if not email or "@" not in email:
        raise ValueError("A valid email address is required.")

    api_key = secrets.token_urlsafe(32)
    owner_id = str(uuid.uuid4())

    try:
        with get_db() as db:
            db.execute(
                """
                INSERT INTO users (id, email, api_key_hash, created_at)
                VALUES (?, ?, ?, ?)
                """,
                (
                    owner_id,
                    email,
                    hash_api_key(api_key),
                    utc_now(),
                ),
            )
    except Exception as exc:
        if "UNIQUE constraint failed" in str(exc):
            raise ValueError("An owner with this email already exists.")
        raise

    return {
        "owner_id": owner_id,
        "email": email,
        "api_key": api_key,
    }


def authenticate_owner(api_key: str):
    if not api_key:
        return None

    key_hash = hash_api_key(api_key)

    with get_db() as db:
        owner = db.execute(
            """
            SELECT id, email, created_at
            FROM users
            WHERE api_key_hash = ?
            """,
            (key_hash,),
        ).fetchone()

    return dict(owner) if owner else None
