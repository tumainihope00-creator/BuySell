from PySide6.QtWidgets import QWidget, QFormLayout, QLineEdit, QDoubleSpinBox, QSpinBox, QPushButton, QMessageBox


class SettingsPage(QWidget):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        form = QFormLayout(self)
        self.auth_token = QLineEdit(str(controller.database.get_setting("auth_token", "")))
        self.auth_token.setReadOnly(True)
        copy_token = QPushButton("Copy Bridge Token")
        copy_token.clicked.connect(self.copy_token)
        self.symbol = QLineEdit(str(controller.database.get_setting("symbol", "XAUUSD")))
        self.buy_lot = QDoubleSpinBox()
        self.buy_lot.setDecimals(2)
        self.buy_lot.setRange(0.01, 1000)
        self.buy_lot.setValue(float(controller.database.get_setting("buy_lot", 0.01)))
        self.sell_lot = QDoubleSpinBox()
        self.sell_lot.setDecimals(2)
        self.sell_lot.setRange(0.01, 1000)
        self.sell_lot.setValue(float(controller.database.get_setting("sell_lot", 0.01)))
        self.deviation = QSpinBox()
        self.deviation.setRange(0, 10000)
        self.deviation.setValue(int(controller.database.get_setting("deviation", 20)))
        self.magic = QSpinBox()
        self.magic.setRange(1, 2147483647)
        self.magic.setValue(int(controller.database.get_setting("magic", 5106001)))
        save = QPushButton("Save Settings")
        save.clicked.connect(self.save)
        form.addRow("Bridge authentication token", self.auth_token)
        form.addRow(copy_token)
        form.addRow("Trading symbol", self.symbol)
        form.addRow("BUY lot size", self.buy_lot)
        form.addRow("SELL lot size", self.sell_lot)
        form.addRow("Maximum price deviation", self.deviation)
        form.addRow("Application magic number", self.magic)
        form.addRow(save)

    def save(self) -> None:
        symbol = self.symbol.text().strip()
        if not symbol or any(char.isspace() for char in symbol):
            QMessageBox.warning(self, "Settings", "Enter a valid symbol without whitespace.")
            return
        self.controller.database.set_setting("symbol", symbol)
        self.controller.database.set_setting("buy_lot", self.buy_lot.value())
        self.controller.database.set_setting("sell_lot", self.sell_lot.value())
        self.controller.database.set_setting("deviation", self.deviation.value())
        self.controller.database.set_setting("magic", self.magic.value())
        self.controller.log("Trading settings saved")
        QMessageBox.information(self, "Settings", "Settings saved.")

    def copy_token(self) -> None:
        from PySide6.QtGui import QGuiApplication
        QGuiApplication.clipboard().setText(self.auth_token.text())
