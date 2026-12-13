from app.database.database import Database


def test_database_initializes_and_persists(tmp_path):
    database = Database(tmp_path / "test.sqlite")
    database.set_setting("symbol", "EURUSD")
    assert database.get_setting("symbol") == "EURUSD"

    database.execute(
        "INSERT INTO accounts(name,role,login,broker,server,terminal_id,enabled)"
        " VALUES(?,?,?,?,?,?,?)",
        ("Buy profile", "BUY", "123", "Broker", "Server", "buy-terminal", 1),
    )
    account = database.fetchone("SELECT * FROM accounts WHERE role='BUY'")
    assert account["login"] == "123"
