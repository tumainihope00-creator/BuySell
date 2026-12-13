from datetime import datetime, timezone

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel, QPushButton,
    QTableWidget, QTableWidgetItem, QMessageBox,
)


class AccountPanel(QGroupBox):
    def __init__(self, role: str):
        super().__init__(f"{role} ACCOUNT")
        self.role = role
        self.layout = QVBoxLayout(self)
        self.identity = QLabel("Not configured")
        self.status = QLabel("Disconnected")
        self.metrics = QLabel("Balance: --  Equity: --  P/L: --")
        self.margin = QLabel("Margin: --  Free: --  Margin level: --")
        self.updated = QLabel("Last update: unavailable")
        self.positions = QTableWidget(0, 6)
        self.positions.setHorizontalHeaderLabels(["Ticket", "Direction", "Symbol", "Volume", "Entry", "P/L"])
        self.close_button = QPushButton(f"CLOSE {role}")
        self.layout.addWidget(self.identity)
        self.layout.addWidget(self.status)
        self.layout.addWidget(self.metrics)
        self.layout.addWidget(self.margin)
        self.layout.addWidget(self.updated)
        self.layout.addWidget(self.positions)
        self.layout.addWidget(self.close_button)

    def update(self, account: dict | None, data: dict | None) -> None:
        if not account:
            self.identity.setText("Not configured")
            self.status.setText("Disconnected")
            self.updated.setText("Last update: unavailable")
            self.positions.setRowCount(0)
            return
        terminal = data or {}
        connected = bool(terminal.get("connected"))
        login = terminal.get("login") or account["login"]
        server = terminal.get("server") or account["server"]
        self.identity.setText(f"Login: {login}  |  Broker: {account['broker']}  |  Server: {server}")
        self.status.setText("Terminal READY" if connected and terminal.get("trade_allowed") else
                            ("Terminal connected, trading unavailable" if connected else "Disconnected"))
        self.metrics.setText(
            f"Balance: {float(terminal.get('balance', 0) or 0):.2f}  "
            f"Equity: {float(terminal.get('equity', 0) or 0):.2f}  "
            f"P/L: {float(terminal.get('profit', 0) or 0):.2f}"
        )
        self.margin.setText(
            f"Margin: {float(terminal.get('margin', 0) or 0):.2f}  "
            f"Free: {float(terminal.get('free_margin', 0) or 0):.2f}  "
            f"Margin level: {float(terminal.get('margin_level', 0) or 0):.2f}%"
        )
        timestamp = terminal.get("reported_at")
        if timestamp:
            self.updated.setText(f"Last update: {timestamp}")
        else:
            self.updated.setText("Last update: unavailable")
        positions = terminal.get("positions", []) if connected else []
        self.positions.setRowCount(len(positions))
        for row, position in enumerate(positions):
            values = [
                position.get("ticket", ""),
                position.get("type", ""),
                position.get("symbol", ""),
                position.get("volume", ""),
                position.get("price_open", ""),
                position.get("profit", ""),
            ]
            for column, value in enumerate(values):
                self.positions.setItem(row, column, QTableWidgetItem(str(value)))


class DashboardPage(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        layout = QVBoxLayout(self)
        accounts_layout = QHBoxLayout()
        self.buy_panel = AccountPanel("BUY")
        self.sell_panel = AccountPanel("SELL")
        self.buy_panel.close_button.clicked.connect(lambda: self.close_role("BUY"))
        self.sell_panel.close_button.clicked.connect(lambda: self.close_role("SELL"))
        accounts_layout.addWidget(self.buy_panel)
        accounts_layout.addWidget(self.sell_panel)
        layout.addLayout(accounts_layout)

        self.combined = QLabel("Combined: Balance --  Equity --  Floating P/L --")
        self.combined.setStyleSheet("font-size: 16px; font-weight: bold; padding: 8px;")
        layout.addWidget(self.combined)
        controls = QHBoxLayout()
        self.open_button = QPushButton("OPEN BOTH")
        self.open_button.setStyleSheet("background: #166534; font-size: 16px;")
        self.close_all_button = QPushButton("CLOSE ALL")
        self.close_all_button.setStyleSheet("background: #991b1b; font-size: 16px;")
        self.open_button.clicked.connect(self.open_both)
        self.close_all_button.clicked.connect(self.close_all)
        controls.addWidget(self.open_button)
        controls.addWidget(self.close_all_button)
        layout.addLayout(controls)
        self.status_message = QLabel("Awaiting account status")
        layout.addWidget(self.status_message)
        self.refresh_status()

    def refresh_status(self) -> None:
        buy = self.controller.get_role_account("BUY")
        sell = self.controller.get_role_account("SELL")
        buy_status = self.controller.status_cache.get(buy["terminal_id"], {}) if buy else {}
        sell_status = self.controller.status_cache.get(sell["terminal_id"], {}) if sell else {}
        self.buy_panel.update(buy, buy_status)
        self.sell_panel.update(sell, sell_status)
        balance = float(buy_status.get("balance", 0) or 0) + float(sell_status.get("balance", 0) or 0)
        equity = float(buy_status.get("equity", 0) or 0) + float(sell_status.get("equity", 0) or 0)
        profit = float(buy_status.get("profit", 0) or 0) + float(sell_status.get("profit", 0) or 0)
        self.combined.setText(f"Combined: Balance {balance:.2f}  Equity {equity:.2f}  Floating P/L {profit:.2f}")

    def open_both(self) -> None:
        ok, message = self.controller.execute_open_both()
        self.status_message.setText(message)
        (QMessageBox.information if ok else QMessageBox.warning)(self, "OPEN BOTH", message)

    def close_role(self, role: str) -> None:
        ok, message = self.controller.execute_close(role)
        self.status_message.setText(message)
        (QMessageBox.information if ok else QMessageBox.warning)(self, f"CLOSE {role}", message)

    def close_all(self) -> None:
        answer = QMessageBox.question(
            self,
            "CLOSE ALL",
            "Close all application-managed positions on BUY and SELL accounts?",
        )
        if answer != QMessageBox.StandardButton.Yes:
            return
        ok, message = self.controller.execute_close_all()
        self.status_message.setText(message)
        (QMessageBox.information if ok else QMessageBox.warning)(self, "CLOSE ALL", message)
