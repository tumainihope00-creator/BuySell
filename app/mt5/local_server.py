import json
import secrets
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Callable
from urllib.parse import urlparse


class LocalServer:
    def __init__(self, host: str, port: int, token: str, status_provider: Callable[[], dict], poll_provider: Callable[[str], dict | None], report_handler: Callable[[dict], None]):
        self.host = host
        self.port = port
        self.token = token
        self.status_provider = status_provider
        self.poll_provider = poll_provider
        self.report_handler = report_handler
        self._httpd: ThreadingHTTPServer | None = None
        self._thread: threading.Thread | None = None

    def start(self) -> None:
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, fmt: str, *args: object) -> None:
                return

            def _authorized(self) -> bool:
                supplied = self.headers.get("Authorization", "")
                return secrets.compare_digest(supplied, f"Bearer {owner.token}")

            def _json(self, status: int, payload: dict) -> None:
                body = json.dumps(payload).encode("utf-8")
                self.send_response(status)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self) -> None:
                path = urlparse(self.path).path
                if path == "/health":
                    self._json(200, {"ok": True})
                elif path == "/status":
                    if not self._authorized():
                        self._json(401, {"error": "Unauthorized"})
                    else:
                        self._json(200, owner.status_provider())
                else:
                    self._json(404, {"error": "Not found"})

            def do_POST(self) -> None:
                if not self._authorized():
                    self._json(401, {"error": "Unauthorized"})
                    return
                length = int(self.headers.get("Content-Length", "0"))
                try:
                    payload = json.loads(self.rfile.read(length).decode("utf-8"))
                except json.JSONDecodeError:
                    self._json(400, {"error": "Invalid JSON"})
                    return
                path = urlparse(self.path).path
                if path == "/poll":
                    terminal_id = str(payload.get("terminal_id", "")).strip()
                    command = owner.poll_provider(terminal_id)
                    self._json(200, {"command": command})
                elif path == "/report":
                    owner.report_handler(payload)
                    self._json(200, {"ok": True})
                else:
                    self._json(404, {"error": "Not found"})

        self._httpd = ThreadingHTTPServer((self.host, self.port), Handler)
        self._thread = threading.Thread(target=self._httpd.serve_forever, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if self._httpd:
            self._httpd.shutdown()
            self._httpd.server_close()
