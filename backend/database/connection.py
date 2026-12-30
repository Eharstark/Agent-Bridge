import os
import sqlite3
from pathlib import Path
from contextlib import contextmanager

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATABASE_PATH = Path(
    os.getenv(
        "AGENTBRIDGE_DB_PATH",
        str(PROJECT_ROOT / "data" / "agentbridge.db")
    )
)

DATABASE_PATH.parent.mkdir(parents=True, exist_ok=True)


@contextmanager
def get_db():
    connection = sqlite3.connect(
        DATABASE_PATH,
        timeout=10
    )

    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def initialize_database():
    with get_db() as db:
        db.executescript("""
            CREATE TABLE IF NOT EXISTS users (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL UNIQUE,
                api_key_hash TEXT NOT NULL UNIQUE,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS agents (
                id TEXT PRIMARY KEY,
                owner_id TEXT NOT NULL,
                endpoint_url TEXT NOT NULL UNIQUE,
                name TEXT,
                description TEXT,
                verification_status TEXT NOT NULL DEFAULT 'pending',
                verification_token_hash TEXT,
                verification_expires_at TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (owner_id) REFERENCES users(id)
            );

            CREATE TABLE IF NOT EXISTS consent_requests (
                id TEXT PRIMARY KEY,
                requester_owner_id TEXT NOT NULL,
                requester_agent_id TEXT NOT NULL,
                target_owner_id TEXT NOT NULL,
                target_agent_id TEXT NOT NULL,
                capability TEXT NOT NULL,
                status TEXT NOT NULL DEFAULT 'pending',
                expires_at TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (requester_owner_id) REFERENCES users(id),
                FOREIGN KEY (requester_agent_id) REFERENCES agents(id),
                FOREIGN KEY (target_owner_id) REFERENCES users(id),
                FOREIGN KEY (target_agent_id) REFERENCES agents(id)
            );

            CREATE TABLE IF NOT EXISTS audit_logs (
                id TEXT PRIMARY KEY,
                actor_user_id TEXT,
                action TEXT NOT NULL,
                resource_type TEXT NOT NULL,
                resource_id TEXT,
                details TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (actor_user_id) REFERENCES users(id)
            );

            CREATE INDEX IF NOT EXISTS idx_agents_owner
            ON agents(owner_id);

            CREATE INDEX IF NOT EXISTS idx_consent_target
            ON consent_requests(target_owner_id, status);

            CREATE INDEX IF NOT EXISTS idx_audit_created
            ON audit_logs(created_at);
        """)
