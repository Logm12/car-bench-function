import json
import os
import sqlite3
from abc import ABC, abstractmethod
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional
from uuid import uuid4

from src.core.config import config


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _json_dumps(value: Any) -> str:
    return json.dumps(value if value is not None else {}, ensure_ascii=False, default=str)


def _json_loads(value: Optional[str], default: Any):
    if not value:
        return default
    try:
        return json.loads(value)
    except json.JSONDecodeError:
        return default


class SessionStore(ABC):
    @abstractmethod
    def create_session(self, driver_id: str, title: Optional[str] = None, thread_id: Optional[str] = None) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def list_sessions(self, driver_id: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def rename_session(self, session_id: str, title: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def delete_session(self, session_id: str) -> bool:
        raise NotImplementedError

    @abstractmethod
    def append_message(self, session_id: str, role: str, content: str, status: Optional[str] = None) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def append_tool_event(
        self,
        session_id: str,
        tool_name: str,
        status: str,
        args: Optional[Dict[str, Any]] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def save_snapshot(
        self,
        session_id: str,
        status: str,
        decision: Optional[str],
        selected_tools: List[str],
        trace: Dict[str, Any],
        latest_response: Dict[str, Any],
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError


class SQLiteSessionStore(SessionStore):
    def __init__(self, db_path: str):
        self.db_path = db_path
        directory = os.path.dirname(db_path)
        if directory:
            os.makedirs(directory, exist_ok=True)
        self._init_db()

    def _connect(self):
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        return conn

    def _init_db(self) -> None:
        with self._connect() as conn:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS sessions (
                    id TEXT PRIMARY KEY,
                    thread_id TEXT NOT NULL,
                    driver_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'idle',
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    deleted_at TEXT
                );

                CREATE INDEX IF NOT EXISTS idx_sessions_driver_updated
                ON sessions(driver_id, updated_at DESC);

                CREATE TABLE IF NOT EXISTS messages (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    role TEXT NOT NULL,
                    content TEXT NOT NULL,
                    status TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );

                CREATE INDEX IF NOT EXISTS idx_messages_session_created
                ON messages(session_id, created_at);

                CREATE TABLE IF NOT EXISTS tool_events (
                    id TEXT PRIMARY KEY,
                    session_id TEXT NOT NULL,
                    tool_name TEXT NOT NULL,
                    status TEXT NOT NULL,
                    args_json TEXT NOT NULL,
                    result_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );

                CREATE INDEX IF NOT EXISTS idx_tool_events_session_created
                ON tool_events(session_id, created_at);

                CREATE TABLE IF NOT EXISTS agent_snapshots (
                    session_id TEXT PRIMARY KEY,
                    status TEXT NOT NULL,
                    decision TEXT,
                    selected_tools_json TEXT NOT NULL,
                    trace_json TEXT NOT NULL,
                    latest_response_json TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    FOREIGN KEY(session_id) REFERENCES sessions(id)
                );
                """
            )

    @staticmethod
    def _title_from_text(text: Optional[str]) -> str:
        clean = (text or "").strip().replace("\n", " ")
        if not clean:
            return "Phiên mới"
        return clean[:48]

    @staticmethod
    def _session_from_row(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "thread_id": row["thread_id"],
            "driver_id": row["driver_id"],
            "title": row["title"],
            "status": row["status"],
            "created_at": row["created_at"],
            "updated_at": row["updated_at"],
        }

    @staticmethod
    def _message_from_row(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "role": row["role"],
            "content": row["content"],
            "status": row["status"],
            "created_at": row["created_at"],
        }

    @staticmethod
    def _tool_event_from_row(row: sqlite3.Row) -> Dict[str, Any]:
        return {
            "id": row["id"],
            "name": row["tool_name"],
            "status": row["status"],
            "args": _json_loads(row["args_json"], {}),
            "result": _json_loads(row["result_json"], {}),
            "time": row["created_at"],
            "created_at": row["created_at"],
        }

    def _touch(self, conn: sqlite3.Connection, session_id: str, status: Optional[str] = None) -> None:
        if status:
            conn.execute(
                "UPDATE sessions SET status = ?, updated_at = ? WHERE id = ?",
                (status, _now(), session_id),
            )
        else:
            conn.execute("UPDATE sessions SET updated_at = ? WHERE id = ?", (_now(), session_id))

    def create_session(self, driver_id: str, title: Optional[str] = None, thread_id: Optional[str] = None) -> Dict[str, Any]:
        timestamp = _now()
        session_id = str(uuid4())
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO sessions(id, thread_id, driver_id, title, status, created_at, updated_at)
                VALUES (?, ?, ?, ?, 'idle', ?, ?)
                """,
                (
                    session_id,
                    thread_id or str(uuid4()),
                    driver_id or "default-driver",
                    self._title_from_text(title),
                    timestamp,
                    timestamp,
                ),
            )
        session = self.get_session(session_id)
        if session is None:
            raise RuntimeError("Failed to create session")
        return session

    def list_sessions(self, driver_id: str) -> List[Dict[str, Any]]:
        with self._connect() as conn:
            rows = conn.execute(
                """
                SELECT * FROM sessions
                WHERE driver_id = ? AND deleted_at IS NULL
                ORDER BY updated_at DESC
                """,
                (driver_id or "default-driver",),
            ).fetchall()
        return [self._session_from_row(row) for row in rows]

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            row = conn.execute(
                "SELECT * FROM sessions WHERE id = ? AND deleted_at IS NULL",
                (session_id,),
            ).fetchone()
            if row is None:
                return None
            messages = conn.execute(
                "SELECT * FROM messages WHERE session_id = ? ORDER BY created_at ASC",
                (session_id,),
            ).fetchall()
            tool_events = conn.execute(
                "SELECT * FROM tool_events WHERE session_id = ? ORDER BY created_at DESC",
                (session_id,),
            ).fetchall()
            snapshot = conn.execute(
                "SELECT * FROM agent_snapshots WHERE session_id = ?",
                (session_id,),
            ).fetchone()

        result = self._session_from_row(row)
        result["messages"] = [self._message_from_row(item) for item in messages]
        result["tool_events"] = [self._tool_event_from_row(item) for item in tool_events]
        if snapshot:
            result["agent_snapshot"] = {
                "status": snapshot["status"],
                "decision": snapshot["decision"],
                "selected_tools": _json_loads(snapshot["selected_tools_json"], []),
                "trace": _json_loads(snapshot["trace_json"], {}),
                "latest_response": _json_loads(snapshot["latest_response_json"], {}),
                "updated_at": snapshot["updated_at"],
            }
        else:
            result["agent_snapshot"] = None
        return result

    def rename_session(self, session_id: str, title: str) -> Optional[Dict[str, Any]]:
        with self._connect() as conn:
            conn.execute(
                "UPDATE sessions SET title = ?, updated_at = ? WHERE id = ? AND deleted_at IS NULL",
                (self._title_from_text(title), _now(), session_id),
            )
        return self.get_session(session_id)

    def delete_session(self, session_id: str) -> bool:
        with self._connect() as conn:
            cursor = conn.execute(
                "UPDATE sessions SET deleted_at = ?, updated_at = ? WHERE id = ? AND deleted_at IS NULL",
                (_now(), _now(), session_id),
            )
        return cursor.rowcount > 0

    def append_message(self, session_id: str, role: str, content: str, status: Optional[str] = None) -> Dict[str, Any]:
        message_id = str(uuid4())
        timestamp = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO messages(id, session_id, role, content, status, created_at)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (message_id, session_id, role, content, status, timestamp),
            )
            self._touch(conn, session_id, status=status)
        return {
            "id": message_id,
            "role": role,
            "content": content,
            "status": status,
            "created_at": timestamp,
        }

    def append_tool_event(
        self,
        session_id: str,
        tool_name: str,
        status: str,
        args: Optional[Dict[str, Any]] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        event_id = str(uuid4())
        timestamp = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO tool_events(id, session_id, tool_name, status, args_json, result_json, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (event_id, session_id, tool_name, status, _json_dumps(args), _json_dumps(result), timestamp),
            )
            self._touch(conn, session_id)
        return {
            "id": event_id,
            "name": tool_name,
            "status": status,
            "args": args or {},
            "result": result or {},
            "time": timestamp,
            "created_at": timestamp,
        }

    def save_snapshot(
        self,
        session_id: str,
        status: str,
        decision: Optional[str],
        selected_tools: List[str],
        trace: Dict[str, Any],
        latest_response: Dict[str, Any],
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        timestamp = _now()
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO agent_snapshots(
                    session_id, status, decision, selected_tools_json, trace_json, latest_response_json, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(session_id) DO UPDATE SET
                    status = excluded.status,
                    decision = excluded.decision,
                    selected_tools_json = excluded.selected_tools_json,
                    trace_json = excluded.trace_json,
                    latest_response_json = excluded.latest_response_json,
                    updated_at = excluded.updated_at
                """,
                (
                    session_id,
                    status,
                    decision,
                    _json_dumps(selected_tools),
                    _json_dumps(trace),
                    _json_dumps(latest_response),
                    timestamp,
                ),
            )
            if thread_id:
                conn.execute(
                    "UPDATE sessions SET thread_id = ?, status = ?, updated_at = ? WHERE id = ?",
                    (thread_id, status, timestamp, session_id),
                )
            else:
                self._touch(conn, session_id, status=status)
        return {
            "status": status,
            "decision": decision,
            "selected_tools": selected_tools,
            "trace": trace,
            "latest_response": latest_response,
            "updated_at": timestamp,
        }


class RemoteSessionStore(SessionStore):
    def __init__(self, url: str, token: str):
        if not url or not token:
            raise RuntimeError("SESSION_REMOTE_URL and SESSION_REMOTE_TOKEN are required when SESSION_STORE_PROVIDER=remote")
        raise NotImplementedError("Remote session store adapter is not implemented yet")

    def create_session(self, driver_id: str, title: Optional[str] = None, thread_id: Optional[str] = None) -> Dict[str, Any]:
        raise NotImplementedError

    def list_sessions(self, driver_id: str) -> List[Dict[str, Any]]:
        raise NotImplementedError

    def get_session(self, session_id: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    def rename_session(self, session_id: str, title: str) -> Optional[Dict[str, Any]]:
        raise NotImplementedError

    def delete_session(self, session_id: str) -> bool:
        raise NotImplementedError

    def append_message(self, session_id: str, role: str, content: str, status: Optional[str] = None) -> Dict[str, Any]:
        raise NotImplementedError

    def append_tool_event(
        self,
        session_id: str,
        tool_name: str,
        status: str,
        args: Optional[Dict[str, Any]] = None,
        result: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError

    def save_snapshot(
        self,
        session_id: str,
        status: str,
        decision: Optional[str],
        selected_tools: List[str],
        trace: Dict[str, Any],
        latest_response: Dict[str, Any],
        thread_id: Optional[str] = None,
    ) -> Dict[str, Any]:
        raise NotImplementedError


def build_session_store() -> SessionStore:
    if config.SESSION_STORE_PROVIDER == "sqlite":
        return SQLiteSessionStore(config.SESSION_DB_PATH)
    if config.SESSION_STORE_PROVIDER == "remote":
        return RemoteSessionStore(config.SESSION_REMOTE_URL, config.SESSION_REMOTE_TOKEN)
    raise RuntimeError("SESSION_STORE_PROVIDER must be 'sqlite' or 'remote'")
