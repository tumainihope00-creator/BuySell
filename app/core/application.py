import os
import secrets
import uuid
from pathlib import Path

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from app.core.configuration import DEFAULTS
from app.database.database import Database
from app.mt5.command_manager import CommandManager
from app.mt5.local_server import LocalServer
from app.mt5.terminal_manager import launch_terminal
from app.trading.validation import validate_lot, validate_symbol
from app.ui.main_window import MainWindow


class ControllerApplication:
    def __init__(self, qt_app: QApplication):
        self.qt_app = qt_app
        base = Path(os.getenv("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "BuySellController"
        base.mkdir(parents=True, exist_ok=True)
        self.database = Database(base / "buysell.sqlite3")
        self.status_cache: dict[str, dict] = {}
        self._install_defaults()

        token = self.database.get_setting("auth_token")
        if not token:
            token = secrets.token_urlsafe(32)
            self.database.set_setting("auth_token", token)
        self.command_manager = CommandManager(self.database)
        port = int(self.database.get_setting("server_port", DEFAULTS["server_port"]))
        self.server = LocalServer("127.0.0.1", port, token, self.status_payload, self.command_manager.poll, self.handle_report)
        self.server.start()

        self.window = MainWindow(self)
        self.timer = QTimer(self.window)
        self.timer.timeout.connect(self.refresh_status)
        self.timer.start(1500)

        self.log("Application started")

    def _install_defaults(self) -> None:
        for key, value in DEFAULTS.items():
            if self.database.get_setting(key) is None:
                self.database.set_setting(key, value)

    def show(self) -> None:
        self.window.show()

    def log(self, message: str, details: str = "", level: str = "INFO") -> None:
        self.database.execute(
            "INSERT INTO activity_logs(level,message,details) VALUES(?,?,?)",
            (level, message, details),
        )
        self.window.refresh_history()

    def handle_report(self, payload: dict) -> None:
        terminal_id = str(payload.get("terminal_id", "")).strip()
        if terminal_id:
            self.status_cache[terminal_id] = payload
        if payload.get("command_id"):
            self.command_manager.report(payload)
        self.window.refresh_status()

    def status_payload(self) -> dict:
        return {"terminals": self.status_cache}

    def refresh_status(self) -> None:
        self.window.refresh_status()

    def save_account(self, data: dict, account_id: int | None = None) -> str | None:
        role = data["role"]
        if role not in {"BUY", "SELL"}:
            return "Choose BUY or SELL role."
        if not data["login"].strip() or not data["broker"].strip() or not data["server"].strip():
            return "Login, broker and server are required."
        if not data["terminal_id"].strip():
            return "Terminal ID is required."

        role_owner = self.database.fetchone("SELECT id FROM accounts WHERE role=? AND id<>?", (role, account_id or -1))
        if role_owner:
            return f"The {role} role is already assigned to another account."
        if account_id:
            self.database.execute(
                "UPDATE accounts SET name=?,role=?,login=?,broker=?,server=?,terminal_id=?,terminal_path=?,"
                "enabled=?,updated_at=strftime('%Y-%m-%dT%H:%M:%fZ','now') WHERE id=?",
                (data["name"], role, data["login"], data["broker"], data["server"], data["terminal_id"],
                 data["terminal_path"], int(data["enabled"]), account_id),
            )
        else:
            self.database.execute(
                "INSERT INTO accounts(name,role,login,broker,server,terminal_id,terminal_path,enabled)"
                " VALUES(?,?,?,?,?,?,?,?)",
                (data["name"], role, data["login"], data["broker"], data["server"], data["terminal_id"],
                 data["terminal_path"], int(data["enabled"])),
            )
        self.log("Account profile saved", f"{role} {data['login']}")
        return None

    def delete_account(self, account_id: int) -> None:
        account = self.database.fetchone("SELECT role FROM accounts WHERE id=?", (account_id,))
        self.database.execute("DELETE FROM accounts WHERE id=?", (account_id,))
        self.log("Account profile removed", account["role"] if account else "")

    def launch_account_terminal(self, account: dict) -> str | None:
        try:
            launch_terminal(account["terminal_path"])
        except (FileNotFoundError, OSError, ValueError) as error:
            return str(error)
        self.log("MT5 terminal launched", f"{account['role']} {account['terminal_path']}")
        return None

    def get_role_account(self, role: str) -> dict | None:
        return self.database.fetchone("SELECT * FROM accounts WHERE role=? AND enabled=1", (role,))

    def execute_open_both(self) -> tuple[bool, str]:
        buy = self.get_role_account("BUY")
        sell = self.get_role_account("SELL")
        if not buy or not sell:
            return False, "Configure and enable both BUY and SELL accounts."

        symbol = str(self.database.get_setting("symbol", ""))
        symbol_error = validate_symbol(symbol)
        if symbol_error:
            return False, symbol_error
        buy_lot = float(self.database.get_setting("buy_lot", 0.01))
        sell_lot = float(self.database.get_setting("sell_lot", 0.01))

        buy_status = self.status_cache.get(buy["terminal_id"], {})
        sell_status = self.status_cache.get(sell["terminal_id"], {})
        if not buy_status or not buy_status.get("connected"):
            return False, "BUY terminal is not connected or has not reported status."
        if not sell_status or not sell_status.get("connected"):
            return False, "SELL terminal is not connected or has not reported status."
        if not buy_status.get("trade_allowed"):
            return False, "BUY terminal is connected, but MT5 trading is not allowed."
        if not sell_status.get("trade_allowed"):
            return False, "SELL terminal is connected, but MT5 trading is not allowed."
        if str(buy_status.get("login")) != str(buy["login"]) or str(buy_status.get("server")) != str(buy["server"]):
            return False, "BUY terminal identity does not match the configured account."
        if str(sell_status.get("login")) != str(sell["login"]) or str(sell_status.get("server")) != str(sell["server"]):
            return False, "SELL terminal identity does not match the configured account."

        buy_specs = buy_status.get("symbol", {})
        sell_specs = sell_status.get("symbol", {})
        for role, status, lot in (("BUY", buy_status, buy_lot), ("SELL", sell_status, sell_lot)):
            specs = status.get("symbol", {})
            error = validate_lot(lot, float(specs.get("min_volume", lot)), float(specs.get("max_volume", lot)),
                                  float(specs.get("volume_step", lot)))
            if error:
                return False, f"{role}: {error}"

        buy_command = self.command_manager.create_command(buy, "open", symbol, buy_lot)
        sell_command = self.command_manager.create_command(sell, "open", symbol, sell_lot)
        self.log("OPEN BOTH submitted", f"BUY {buy_command['id']} / SELL {sell_command['id']}")
        return True, "OPEN BOTH submitted. Awaiting independent execution confirmation."

    def execute_close(self, role: str) -> tuple[bool, str]:
        account = self.get_role_account(role)
        if not account:
            return False, f"No enabled {role} account is configured."
        status = self.status_cache.get(account["terminal_id"], {})
        if not status or not status.get("connected"):
            return False, f"{role} terminal is not connected."
        command = self.command_manager.create_command(account, "close_managed")
        self.log(f"CLOSE {role} submitted", command["id"])
        return True, f"CLOSE {role} submitted. Awaiting confirmation."

    def execute_close_all(self) -> tuple[bool, str]:
        results = []
        success = True
        for role in ("BUY", "SELL"):
            ok, message = self.execute_close(role)
            success = success and ok
            results.append(message)
        self.log("CLOSE ALL submitted", " | ".join(results))
        return success, " | ".join(results)
