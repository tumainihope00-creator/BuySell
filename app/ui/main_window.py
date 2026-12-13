from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from PySide6.QtWidgets import QMainWindow, QMessageBox, QTabWidget

from app.ui.dashboard import DashboardPage
from app.ui.accounts import AccountsPage
from app.ui.settings import SettingsPage
from app.ui.history import HistoryPage


class MainWindow(QMainWindow):
    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.setWindowTitle("BUY/SELL Desktop Controller")
        self.resize(1180, 720)

        tabs = QTabWidget()
        self.dashboard = DashboardPage(controller)
        self.accounts = AccountsPage(controller)
        self.settings = SettingsPage(controller)
        self.history = HistoryPage(controller)
        tabs.addTab(self.dashboard, "Dashboard")
        tabs.addTab(self.accounts, "Accounts")
        tabs.addTab(self.settings, "Settings")
        tabs.addTab(self.history, "History")
        self.setCentralWidget(tabs)
        self.apply_theme()

    def apply_theme(self) -> None:
        self.setStyleSheet("""
            QMainWindow, QDialog, QWidget { background: #111827; color: #e5e7eb; }
            QTabWidget::pane { border: 1px solid #374151; }
            QTabBar::tab { background: #1f2937; color: #d1d5db; padding: 9px 18px; }
            QTabBar::tab:selected { background: #374151; color: white; }
            QLineEdit, QDoubleSpinBox, QComboBox, QTableWidget {
                background: #1f2937; color: #f9fafb; border: 1px solid #4b5563;
                border-radius: 4px; padding: 5px;
            }
            QPushButton { background: #374151; color: white; border: 1px solid #4b5563;
                border-radius: 5px; padding: 8px 12px; font-weight: bold; }
            QPushButton:hover { background: #4b5563; }
            QTableWidget { gridline-color: #374151; }
            QHeaderView::section { background: #374151; color: white; padding: 6px; }
        """)

    def refresh_status(self) -> None:
        self.dashboard.refresh_status()

    def refresh_history(self) -> None:
        self.history.refresh()
