"""Local, controlled Jira source for offline tests and gates.

A tiny HTTP server speaking just enough of the Jira REST API
(`GET /rest/api/2/issue/<KEY>`) for the app to verify its references.
Each instance owns its own data, so gates can run independent sources.
"""

from __future__ import annotations

import json
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer


DEFAULT_ISSUES = {
    "OCPSTRAT-4135": {
        "summary": "Deterministic LB IP, Day 1",
        "status": "In Progress",
    },
    "OCPSTRAT-9": {
        "summary": "Iniciativa de ejemplo",
        "status": "To Do",
    },
}


class MockJira:
    """Thread-safe mock Jira with per-instance issues and failure toggle."""

    def __init__(self, issues: dict | None = None):
        self.issues = {k: dict(v) for k, v in (issues or DEFAULT_ISSUES).items()}
        self.fail = False  # when True, every request returns 503
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self._thread = threading.Thread(target=self._server.serve_forever, daemon=True)
        self._thread.start()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}"

    def stop(self):
        self._server.shutdown()
        self._server.server_close()

    def _make_handler(self):
        owner = self

        class Handler(BaseHTTPRequestHandler):
            def do_GET(self):
                if owner.fail or not self.path.startswith("/rest/api/2/issue/"):
                    self.send_response(503)
                    self.end_headers()
                    return
                key = self.path.rsplit("/", 1)[-1]
                issue = owner.issues.get(key)
                if issue is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                body = json.dumps({
                    "id": key,
                    "key": key,
                    "self": f"{owner.base_url}/browse/{key}",
                    "fields": {"summary": issue["summary"],
                               "status": {"name": issue["status"]}},
                }).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def log_message(self, *args):
                pass

        return Handler
