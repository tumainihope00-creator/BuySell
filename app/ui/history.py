from PySide6.QtWidgets import QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem


class HistoryPage(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        layout = QVBoxLayout(self)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Time", "Level", "Message", "Details", "Command"])
        layout.addWidget(self.table)
        self.refresh()

    def refresh(self) -> None:
        rows = self.controller.database.fetchall(
            "SELECT created_at,level,message,details FROM activity_logs ORDER BY id DESC LIMIT 500"
        )
        commands = self.controller.database.fetchall(
            "SELECT id,state,action,role,symbol,volume,response_json,error,created_at "
            "FROM execution_commands ORDER BY created_at DESC LIMIT 500"
        )
        combined = [(row["created_at"], row["level"], row["message"], row["details"], "") for row in rows]
        combined.extend((row["created_at"], row["state"], f"{row['role']} {row['action']}",
                         row["error"] or row["response_json"] or "", row["id"]) for row in commands)
        combined.sort(key=lambda item: item[0], reverse=True)
        self.table.setRowCount(len(combined))
        for r, values in enumerate(combined):
            for c, value in enumerate(values):
                self.table.setItem(r, c, QTableWidgetItem(str(value or "")))
