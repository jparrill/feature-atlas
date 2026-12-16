"""Shared helpers for gate checks: real server + independent local Jira."""

from __future__ import annotations

import os
import socket
import tempfile
import threading
import urllib.request

from app import server
from tests.mock_jira import MockJira

PREFIX = "/gate"


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


class AppHarness:
    """Starts the real app with an independent mock Jira and temp storage."""

    def __init__(self, prefix: str = PREFIX):
        self.prefix = prefix
        self.jira = MockJira()
        self.tmp = tempfile.TemporaryDirectory(prefix="fa-gate-")
        self.port = free_port()
        self.saved = {}
        self._start()

    def _start(self):
        for key, val in (
            ("FACTORY_APP_PATH", self.prefix),
            ("FA_DATA_DIR", self.tmp.name),
            ("JIRA_BASE_URL", self.jira.base_url),
            ("JIRA_USER", "gate-reader"),
            ("JIRA_TOKEN", "gate-token-do-not-log"),
        ):
            self.saved[key] = os.environ.get(key)
            os.environ[key] = val
        self.httpd = server.make_server("127.0.0.1", self.port)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.port}{self.prefix}"

    @property
    def url(self) -> str:
        return self.base + "/"

    def stop(self):
        self.httpd.shutdown()
        self.httpd.server_close()
        self.httpd.storage.close()
        for key, val in self.saved.items():
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val
        self.tmp.cleanup()
        self.jira.stop()


def wait_for(url: str, timeout: float = 10.0) -> None:
    import time
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return
        except Exception:
            time.sleep(0.1)
    raise RuntimeError(f"server did not come up at {url}")
