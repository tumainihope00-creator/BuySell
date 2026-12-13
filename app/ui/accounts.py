from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QTableWidget, QTableWidgetItem,
    QPushButton, QDialog, QFormLayout, QLineEdit, QComboBox, QCheckBox, QMessageBox,
)


class AccountDialog(QDialog):
    def __init__(self, data: dict | None = None):
        super().__init__()
        self.setWindowTitle("Account Profile")
        self.resize(480, 360)
        form = QFormLayout(self)
        self.name = QLineEdit(data["name"] if data else "")
        self.role = QComboBox()
        self.role.addItems(["BUY", "SELL"])
        if data:
            self.role.setCurrentText(data["role"])
        self.login = QLineEdit(data["login"] if data else "")
        self.broker = QLineEdit(data["broker"] if data else "")
        self.server = QLineEdit(data["server"] if data else "")
        self.terminal_id = QLineEdit(data["terminal_id"] if data else "")
        self.terminal_path = QLineEdit(data["terminal_path"] if data else "")
        self.enabled = QCheckBox("Enabled")
        self.enabled.setChecked(bool(data["enabled"]) if data else True)
        form.addRow("Profile name", self.name)
        form.addRow("Role", self.role)
        form.addRow("Account login", self.login)
        form.addRow("Broker", self.broker)
        form.addRow("Server", self.server)
        form.addRow("Terminal ID", self.terminal_id)
        form.addRow("Terminal path", self.terminal_path)
        form.addRow("", self.enabled)
        buttons = QHBoxLayout()
        save = QPushButton("Save")
        cancel = QPushButton("Cancel")
        save.clicked.connect(self.accept)
        cancel.clicked.connect(self.reject)
        buttons.addWidget(save)
        buttons.addWidget(cancel)
        form.addRow(buttons)

    def values(self) -> dict:
        return {
            "name": self.name.text().strip(),
            "role": self.role.currentText(),
            "login": self.login.text().strip(),
            "broker": self.broker.text().strip(),
            "server": self.server.text().strip(),
            "terminal_id": self.terminal_id.text().strip(),
            "terminal_path": self.terminal_path.text().strip(),
            "enabled": self.enabled.isChecked(),
        }


class AccountsPage(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        layout = QVBoxLayout(self)
        toolbar = QHBoxLayout()
        add = QPushButton("Add Account")
        edit = QPushButton("Edit Selected")
        delete = QPushButton("Remove Selected")
        launch = QPushButton("Launch Selected Terminal")
        add.clicked.connect(self.add_account)
        edit.clicked.connect(self.edit_account)
        delete.clicked.connect(self.delete_account)
        launch.clicked.connect(self.launch_terminal)
        toolbar.addWidget(add)
        toolbar.addWidget(edit)
        toolbar.addWidget(delete)
        toolbar.addWidget(launch)
        toolbar.addStretch()
        layout.addLayout(toolbar)

        self.table = QTableWidget(0, 8)
        self.table.setHorizontalHeaderLabels(["ID", "Name", "Role", "Login", "Broker", "Server", "Terminal", "Enabled"])
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self) -> None:
        rows = self.controller.database.fetchall(
            "SELECT id,name,role,login,broker,server,terminal_id,enabled FROM accounts ORDER BY role"
        )
        self.table.setRowCount(len(rows))
        for row_index, row in enumerate(rows):
            values = [row["id"], row["name"], row["role"], row["login"], row["broker"], row["server"],
                      row["terminal_id"], "Yes" if row["enabled"] else "No"]
            for column, value in enumerate(values):
                self.table.setItem(row_index, column, QTableWidgetItem(str(value)))

    def selected_account(self) -> dict | None:
        row = self.table.currentRow()
        if row < 0:
            return None
        account_id = int(self.table.item(row, 0).text())
        return self.controller.database.fetchone("SELECT * FROM accounts WHERE id=?", (account_id,))

    def add_account(self) -> None:
        dialog = AccountDialog()
        if dialog.exec():
            error = self.controller.save_account(dialog.values())
            if error:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Account", error)
            self.refresh()

    def edit_account(self) -> None:
        account = self.selected_account()
        if not account:
            return
        dialog = AccountDialog(account)
        if dialog.exec():
            error = self.controller.save_account(dialog.values(), account["id"])
            if error:
                from PySide6.QtWidgets import QMessageBox
                QMessageBox.warning(self, "Account", error)
            self.refresh()

    def delete_account(self) -> None:
        account = self.selected_account()
        if account:
            self.controller.delete_account(account["id"])
            self.refresh()

    def launch_terminal(self) -> None:
        account = self.selected_account()
        if not account:
            QMessageBox.information(self, "Launch Terminal", "Select an account first.")
            return
        error = self.controller.launch_account_terminal(account)
        if error:
            QMessageBox.critical(self, "Could Not Launch Terminal", error)
            return
        QMessageBox.information(self, "Launch Terminal", f"Launched the terminal for {account['role']}.")
