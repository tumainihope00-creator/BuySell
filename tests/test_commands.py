from app.database.database import Database
from app.mt5.command_manager import CommandManager


def test_command_routing_and_duplicate_protection(tmp_path):
    database = Database(tmp_path / "commands.sqlite")
    database.execute(
        "INSERT INTO accounts(name,role,login,broker,server,terminal_id,enabled)"
        " VALUES(?,?,?,?,?,?,?)",
        ("Buy", "BUY", "123", "Broker", "Server", "buy-terminal", 1),
    )
    account = database.fetchone("SELECT * FROM accounts WHERE role='BUY'")
    manager = CommandManager(database)

    command = manager.create_command(account, "open", "XAUUSD", 0.01)
    assert command["role"] == "BUY"
    assert command["terminal_id"] == "buy-terminal"
    assert command["order_type"] == "BUY"
    assert manager.poll("buy-terminal")["id"] == command["id"]

    manager.report({
        "terminal_id": "buy-terminal",
        "command_id": command["id"],
        "state": "CONFIRMED",
    })
    row = database.fetchone("SELECT state FROM execution_commands WHERE id=?", (command["id"],))
    assert row["state"] == "CONFIRMED"
    assert manager.poll("buy-terminal") is None


def test_terminal_id_cannot_report_for_other_account(tmp_path):
    database = Database(tmp_path / "account-check.sqlite")
    database.execute(
        "INSERT INTO accounts(name,role,login,broker,server,terminal_id,enabled)"
        " VALUES(?,?,?,?,?,?,?)",
        ("Buy", "BUY", "123", "Broker", "Server", "buy-terminal", 1),
    )
    account = database.fetchone("SELECT * FROM accounts WHERE role='BUY'")
    manager = CommandManager(database)
    command = manager.create_command(account, "open", "XAUUSD", 0.01)
    manager.report({
        "terminal_id": "wrong-terminal",
        "command_id": command["id"],
        "state": "CONFIRMED",
    })
    row = database.fetchone("SELECT state FROM execution_commands WHERE id=?", (command["id"],))
    assert row["state"] == "PENDING"
