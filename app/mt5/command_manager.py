import json
import uuid
from typing import Any

from app.database.database import Database


class CommandManager:
    def __init__(self, database: Database):
        self.database = database
        self._queues: dict[str, dict[str, Any]] = {}

    def create_command(self, account: dict[str, Any], action: str, symbol: str = "", volume: float = 0.0) -> dict[str, Any]:
        command_id = str(uuid.uuid4())
        order_type = "BUY" if action == "open_buy" or account.get("role") == "BUY" else "SELL"
        payload = {
            "id": command_id,
            "terminal_id": account["terminal_id"],
            "role": account["role"],
            "action": action,
            "symbol": symbol,
            "volume": volume,
            "order_type": order_type,
            "deviation": self.database.get_setting("deviation", 20),
            "magic": self.database.get_setting("magic", 5106001),
        }
        self.database.execute(
            "INSERT INTO execution_commands(id,account_id,role,action,symbol,volume,state,request_json) "
            "VALUES(?,?,?,?,?,?,'PENDING',?)",
            (command_id, account["id"], account["role"], action, symbol, volume, json.dumps(payload)),
        )
        self._queues[account["terminal_id"]] = payload
        self.database.execute(
            "INSERT INTO activity_logs(level,message,details) VALUES('INFO','Command created',?)",
            (json.dumps({"command_id": command_id, "action": action, "role": account["role"]}),),
        )
        return payload

    def poll(self, terminal_id: str) -> dict[str, Any] | None:
        command = self._queues.get(terminal_id)
        if not command:
            return None
        self.database.execute(
            "UPDATE execution_commands SET state='SENT',updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
            (command["id"],),
        )
        return command

    def report(self, payload: dict[str, Any]) -> None:
        command_id = str(payload.get("command_id", ""))
        state = str(payload.get("state", "UNKNOWN")).upper()
        if state not in {"CONFIRMED", "REJECTED", "FAILED", "UNKNOWN"}:
            state = "UNKNOWN"
        row = self.database.fetchone("SELECT * FROM execution_commands WHERE id=?", (command_id,))
        if not row:
            return
        terminal_id = str(payload.get("terminal_id", ""))
        account = self.database.fetchone("SELECT * FROM accounts WHERE id=?", (row["account_id"],))
        if account and terminal_id and account["terminal_id"] != terminal_id:
            return
        self.database.execute(
            "UPDATE execution_commands SET state=?,response_json=?,error=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') "
            "WHERE id=?",
            (state, json.dumps(payload), payload.get("error"), command_id),
        )
        if state in {"CONFIRMED", "REJECTED", "FAILED"}:
            self.database.execute(
                "INSERT INTO trade_records(command_id,account_id,role,symbol,action,volume,ticket,"
                "order_type,open_price,close_price,profit,status,error) "
                "VALUES(?,?,?,?,?,?,?,?,?,?,?,?,?)",
                (command_id, row["account_id"], row["role"], row["symbol"], row["action"], row["volume"],
                 payload.get("ticket"), payload.get("order_type"), payload.get("open_price"),
                 payload.get("close_price"), payload.get("profit"), state, payload.get("error")),
            )
        if state in {"CONFIRMED", "REJECTED", "FAILED"}:
            self._queues.pop(terminal_id, None)
        self.database.execute(
            "INSERT INTO activity_logs(level,message,details) VALUES(?, ?, ?)",
            ("ERROR" if state in {"REJECTED", "FAILED"} else "INFO",
             f"Execution {state.lower()}",
             json.dumps(payload)),
        )
