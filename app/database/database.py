import json
import sqlite3
from pathlib import Path
from typing import Any, Iterable, Optional


SCHEMA = """
CREATE TABLE IF NOT EXISTS schema_meta (
    version INTEGER PRIMARY KEY,
    applied_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS accounts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('BUY','SELL','')),
    login TEXT NOT NULL,
    broker TEXT NOT NULL,
    server TEXT NOT NULL,
    terminal_id TEXT NOT NULL,
    terminal_path TEXT NOT NULL DEFAULT '',
    enabled INTEGER NOT NULL DEFAULT 1,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    UNIQUE(role),
    UNIQUE(terminal_id)
);
CREATE TABLE IF NOT EXISTS settings (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL,
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS execution_commands (
    id TEXT PRIMARY KEY,
    account_id INTEGER,
    role TEXT NOT NULL,
    action TEXT NOT NULL,
    symbol TEXT,
    volume REAL,
    state TEXT NOT NULL DEFAULT 'PENDING',
    request_json TEXT NOT NULL,
    response_json TEXT,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    updated_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now')),
    FOREIGN KEY(account_id) REFERENCES accounts(id)
);
CREATE TABLE IF NOT EXISTS trade_records (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    command_id TEXT,
    account_id INTEGER,
    role TEXT,
    symbol TEXT,
    action TEXT,
    volume REAL,
    ticket TEXT,
    order_type TEXT,
    open_price REAL,
    close_price REAL,
    profit REAL,
    status TEXT,
    error TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE TABLE IF NOT EXISTS activity_logs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    level TEXT NOT NULL DEFAULT 'INFO',
    message TEXT NOT NULL,
    details TEXT,
    created_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%fZ', 'now'))
);
CREATE INDEX IF NOT EXISTS idx_commands_state ON execution_commands(state);
CREATE INDEX IF NOT EXISTS idx_trade_command ON trade_records(command_id);
CREATE INDEX IF NOT EXISTS idx_activity_created ON activity_logs(created_at);
"""


class Database:
    def __init__(self, path: str | Path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.initialize()

    def connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        return connection

    def initialize(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
            existing = connection.execute("SELECT COALESCE(MAX(version), 0) FROM schema_meta").fetchone()[0]
            if existing == 0:
                connection.execute("INSERT INTO schema_meta(version) VALUES (1)")

    def execute(self, sql: str, parameters: Iterable[Any] = ()) -> int:
        with self.connect() as connection:
            cursor = connection.execute(sql, tuple(parameters))
            return cursor.lastrowid

    def fetchall(self, sql: str, parameters: Iterable[Any] = ()) -> list[dict[str, Any]]:
        with self.connect() as connection:
            return [dict(row) for row in connection.execute(sql, tuple(parameters)).fetchall()]

    def fetchone(self, sql: str, parameters: Iterable[Any] = ()) -> Optional[dict[str, Any]]:
        with self.connect() as connection:
            row = connection.execute(sql, tuple(parameters)).fetchone()
            return dict(row) if row else None

    def set_setting(self, key: str, value: Any) -> None:
        serialized = json.dumps(value) if not isinstance(value, str) else value
        self.execute(
            "INSERT INTO settings(key,value) VALUES (?,?) "
            "ON CONFLICT(key) DO UPDATE SET value=excluded.value,"
            " updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now')",
            (key, serialized),
        )

    def get_setting(self, key: str, default: Any = None) -> Any:
        row = self.fetchone("SELECT value FROM settings WHERE key=?", (key,))
        if not row:
            return default
        try:
            return json.loads(row["value"])
        except json.JSONDecodeError:
            return row["value"]
