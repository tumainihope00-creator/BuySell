import os
import subprocess
from pathlib import Path


def launch_terminal(terminal_path: str) -> None:
    expanded_path = os.path.expandvars(os.path.expanduser(terminal_path.strip().strip('"')))
    executable = Path(expanded_path)
    if not expanded_path:
        raise ValueError("No terminal path is configured for this account.")
    if not executable.is_file():
        raise FileNotFoundError(f"MT5 terminal executable was not found:\n{executable}")

    subprocess.Popen([str(executable)], cwd=str(executable.parent))
