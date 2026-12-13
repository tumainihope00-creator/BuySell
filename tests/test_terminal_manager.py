import pytest

from app.mt5 import terminal_manager


def test_launch_terminal_uses_configured_executable(tmp_path, monkeypatch):
    executable = tmp_path / "terminal64.exe"
    executable.touch()
    calls = []

    def fake_popen(command, cwd):
        calls.append((command, cwd))

    monkeypatch.setattr(terminal_manager.subprocess, "Popen", fake_popen)
    terminal_manager.launch_terminal(str(executable))

    assert calls == [([str(executable)], str(tmp_path))]


def test_launch_terminal_reports_missing_path():
    with pytest.raises(ValueError, match="No terminal path"):
        terminal_manager.launch_terminal("")


def test_launch_terminal_reports_missing_executable(tmp_path):
    with pytest.raises(FileNotFoundError, match="not found"):
        terminal_manager.launch_terminal(str(tmp_path / "missing.exe"))
