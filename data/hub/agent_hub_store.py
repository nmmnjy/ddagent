"""SQLite persistence for the multi-agent hub."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Optional

from loguru import logger

from config.settings import settings


class AgentHubStore:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = Path(db_path) if db_path else settings.get_database_path()
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

    @contextmanager
    def _connection(self):
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        try:
            yield conn
            conn.commit()
        finally:
            conn.close()

    def _init_schema(self) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                CREATE TABLE IF NOT EXISTS hub_runs (
                    run_id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    operation_id TEXT NOT NULL,
                    user_input TEXT NOT NULL,
                    assistant_output TEXT,
                    status TEXT NOT NULL,
                    error TEXT,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_hub_runs_session
                ON hub_runs(session_id)
                """
            )
            conn.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_hub_runs_agent
                ON hub_runs(agent_id)
                """
            )

    def create_run(
        self,
        run_id: str,
        session_id: str,
        agent_id: str,
        operation_id: str,
        user_input: str,
        status: str = "running",
    ) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                INSERT INTO hub_runs (run_id, session_id, agent_id, operation_id, user_input, status)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (run_id, session_id, agent_id, operation_id, user_input, status),
            )

    def finish_run(self, run_id: str, assistant_output: str, status: str = "success", error: str | None = None) -> None:
        with self._connection() as conn:
            conn.execute(
                """
                UPDATE hub_runs
                SET assistant_output = ?, status = ?, error = ?, updated_at = CURRENT_TIMESTAMP
                WHERE run_id = ?
                """,
                (assistant_output, status, error, run_id),
            )

    def list_runs(self, limit: int = 50, agent_id: str | None = None) -> list[dict]:
        with self._connection() as conn:
            if agent_id:
                rows = conn.execute(
                    """
                    SELECT * FROM hub_runs
                    WHERE agent_id = ?
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (agent_id, limit),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT * FROM hub_runs
                    ORDER BY created_at DESC
                    LIMIT ?
                    """,
                    (limit,),
                ).fetchall()

        return [dict(row) for row in rows]


_hub_store: AgentHubStore | None = None


def get_hub_store() -> AgentHubStore:
    global _hub_store
    if _hub_store is None:
        logger.info("Initializing AgentHubStore")
        _hub_store = AgentHubStore()
    return _hub_store
