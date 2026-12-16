"""Local, controlled Jira source for offline tests and gates.

A tiny HTTP server speaking just enough of the Jira REST API
(``GET /rest/api/2/issue/<KEY>``) for the app to verify its references and
discover its scope (hierarchy, explicit links, release targets).

Each issue may define: ``summary``, ``status``, ``type``, ``parent``
(formal hierarchy parent key), ``links`` (list of ``{key,name,outgoing}``)
and ``target_versions`` (list of release names; omit the key entirely to
model "field absent from the response", which the app treats as
unverifiable, not empty). It may also define ``dev_links``: a list of
``{"repo": "owner/name", "number": 123}`` representing Jira development
links to GitHub pull requests (spec §4.5, source 3).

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
            def _send_json(self, code, obj):
                body = json.dumps(obj).encode()
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                if owner.fail:
                    self.send_response(503)
                    self.end_headers()
                    return
                if self.path.startswith("/rest/api/2/search"):
                    # JQL of the form: parent = "KEY" (URL-encoded in the query)
                    import re as _re
                    import urllib.parse as _up
                    decoded = _up.unquote(self.path)
                    m = _re.search(r'parent\s*=\s*"([^"]+)"', decoded)
                    parent = m.group(1) if m else None
                    kids = sorted(k for k, v in owner.issues.items()
                                   if v.get("parent") == parent)
                    self._send_json(200, {
                        "issues": [{"key": k} for k in kids],
                        "total": len(kids),
                    })
                    return
                if not self.path.startswith("/rest/api/2/issue/"):
                    self.send_response(503)
                    self.end_headers()
                    return
                key = self.path.rsplit("/", 1)[-1]
                issue = owner.issues.get(key)
                if issue is None:
                    self.send_response(404)
                    self.end_headers()
                    return
                fields = {
                    "summary": issue["summary"],
                    "status": {"name": issue["status"]},
                }
                if "type" in issue:
                    fields["issuetype"] = {"name": issue["type"]}
                if "parent" in issue:
                    fields["parent"] = {"key": issue["parent"]}
                if "links" in issue:
                    fields["issuelinks"] = [
                        {
                            "outgoing": ln.get("outgoing", True),
                            "type": {"name": ln["name"]},
                            **( {"outwardIssue": {"key": ln["key"]} }
                               if ln.get("outgoing", True)
                               else {"inwardIssue": {"key": ln["key"]}} ),
                        }
                        for ln in issue["links"]
                    ]
                if "target_versions" in issue:
                    fields["customfield_10855"] = [
                        {"name": v} for v in issue["target_versions"]
                    ]
                if "dev_links" in issue:
                    # Jira development links: explicit references to PRs.
                    fields["customfield_10212"] = [
                        {"repo": ln["repo"], "number": ln["number"]}
                        for ln in issue["dev_links"]
                    ]
                self._send_json(200, {
                    "id": key,
                    "key": key,
                    "self": f"{owner.base_url}/browse/{key}",
                    "fields": fields,
                })

            def log_message(self, *args):
                pass

        return Handler
