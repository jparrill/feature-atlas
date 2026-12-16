"""Local, controlled GitHub source for offline tests and gates.

A tiny HTTP server speaking just enough of the GitHub REST API for the app to
discover PRs:

* ``GET /repos/{owner}/{name}/pulls/{number}``  -> one PR (or 404).
* ``GET /repos/{owner}/{name}/pulls?state=all`` -> repository PR list.
* ``GET /search/issues`` -> search PR titles and bodies across repositories.
* ``GET /repos/{owner}/{name}/commits/{sha}/check-runs`` -> CI aggregate.

Each instance owns its own data, so gates can run independent sources. A PR
entry may define: ``number``, ``title``, ``body``, ``state`` (one of the four
public states: ``draft``/``open``/``merged``/``closed``), ``base``, ``head``,
``head_sha``, ``mergeable``, ``mergeable_state``, ``review_decision``,
``check_runs`` (list of ``{"status", "conclusion"}``) and ``user``.
"""

from __future__ import annotations

import json
import threading
import urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

DEFAULT = {
    "openshift/hypershift": [
        {
            "number": 10612,
            "title": "Fix LB IP for CNTRLPLANE-5200",
            "body": "Refs CNTRLPLANE-5276.",
            "state": "open",
            "base": "main",
            "head": "fix-lb-ip",
            "head_sha": "abc123",
            "mergeable": True,
            "mergeable_state": "clean",
            "review_decision": "APPROVED",
            "check_runs": [
                {"status": "completed", "conclusion": "success"},
                {"status": "completed", "conclusion": "success"},
            ],
            "user": "dev1",
        },
        {
            "number": 10613,
            "title": "Backport fix to release-4.19",
            "body": "Backport of #10612 to release-4.19 (CNTRLPLANE-5200).",
            "state": "merged",
            "base": "release-4.19",
            "head": "bp-lb-ip",
            "head_sha": "def456",
            "mergeable": True,
            "mergeable_state": "clean",
            "review_decision": "APPROVED",
            "check_runs": [
                {"status": "completed", "conclusion": "success"},
            ],
            "user": "dev1",
        },
        {
            "number": 10614,
            "title": "WIP: CNTRLPLANE-5201 draft",
            "body": "Draft for CNTRLPLANE-5201.",
            "state": "draft",
            "base": "main",
            "head": "wip-5201",
            "head_sha": "aaa111",
            "mergeable": True,
            "mergeable_state": "clean",
            "review_decision": None,
            "check_runs": [
                {"status": "completed", "conclusion": "failure"},
            ],
            "user": "dev2",
        },
        {
            "number": 10615,
            "title": "Stale PR CNTRLPLANE-5202",
            "body": "Closed without merge for CNTRLPLANE-5202.",
            "state": "closed",
            "base": "main",
            "head": "stale-5202",
            "head_sha": "bbb222",
            "mergeable": False,
            "mergeable_state": "dirty",
            "review_decision": "CHANGES_REQUESTED",
            "check_runs": [
                {"status": "completed", "conclusion": "failure"},
            ],
            "user": "dev3",
        },
    ],
    "openshift/release": [
        {
            "number": 20001,
            "title": "Release 4.19 z-stream",
            "body": "Refs OCPSTRAT-4135.",
            "state": "open",
            "base": "release-4.19",
            "head": "z-stream",
            "head_sha": "ccc333",
            "mergeable": True,
            "mergeable_state": "clean",
            "review_decision": "APPROVED",
            "check_runs": [
                {"status": "completed", "conclusion": "success"},
            ],
            "user": "rel1",
        },
    ],
}


def _gh_state(entry: dict) -> dict:
    """Translate the mock entry's public state to GitHub's raw fields."""
    s = entry["state"]
    if s == "draft":
        return {"state": "open", "draft": True, "merged_at": None}
    if s == "merged":
        return {"state": "closed", "draft": False,
                "merged_at": "2026-12-01T00:00:00Z"}
    if s == "closed":
        return {"state": "closed", "draft": False, "merged_at": None}
    return {"state": "open", "draft": False, "merged_at": None}


def _gh_pr(entry: dict, repo: str) -> dict:
    st = _gh_state(entry)
    return {
        "number": entry["number"],
        "title": entry["title"],
        "body": entry.get("body", ""),
        "state": st["state"],
        "draft": st["draft"],
        "merged_at": st["merged_at"],
        "html_url": f"https://github.com/{repo}/pull/{entry['number']}",
        "base": {"ref": entry.get("base", "main")},
        "head": {"ref": entry.get("head", "feature"),
                 "sha": entry.get("head_sha", "sha")},
        "mergeable": entry.get("mergeable", True),
        "mergeable_state": entry.get("mergeable_state", "clean"),
        "review_decision": entry.get("review_decision"),
        "review_comments": 0,
        "created_at": "2026-12-01T00:00:00Z",
        "updated_at": "2026-12-02T00:00:00Z",
        "closed_at": st["merged_at"],
        "user": {"login": entry.get("user", "dev")},
        "additions": 10, "deletions": 5, "changed_files": 1,
    }


class MockGithub:
    """Thread-safe mock GitHub with per-instance PRs and failure toggle."""

    def __init__(self, prs: dict | None = None):
        # {repo: [entry, ...]}
        self.prs = {r: [dict(p) for p in v]
                    for r, v in (prs or DEFAULT).items()}
        self.fail = False  # when True, every request returns 503
        self._server = ThreadingHTTPServer(("127.0.0.1", 0), self._make_handler())
        self._thread = threading.Thread(target=self._server.serve_forever,
                                        daemon=True)
        self._thread.start()

    @property
    def base_url(self) -> str:
        return f"http://127.0.0.1:{self._server.server_address[1]}/api/v3"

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
                parts = urllib.parse.urlsplit(self.path)
                # Strip the /api/v3 prefix the client appends.
                path = parts.path
                if path.startswith("/api/v3"):
                    path = path[len("/api/v3"):] or "/"
                segs = [s for s in path.split("/") if s]
                if not segs:
                    self.send_response(404)
                    self.end_headers()
                    return
                # /repos/{owner}/{name}/... — the repo is two segments.
                if segs and segs[0] == "repos" and len(segs) >= 4:
                    repo = segs[1] + "/" + segs[2]
                    rest = segs[3:]
                    if len(rest) == 3 and rest[0] == "pulls" and rest[2] == "reviews":
                        self._send_json(200, [{"user": {"login": "reviewer"}, "state": "COMMENTED"}])
                        return
                    # /repos/{repo}/pulls/{number}
                    if len(rest) == 2 and rest[0] == "pulls" and rest[1].isdigit():
                        number = int(rest[1])
                        for entry in owner.prs.get(repo, []):
                            if entry["number"] == number:
                                self._send_json(200, _gh_pr(entry, repo))
                                return
                        self.send_response(404)
                        self.end_headers()
                        return
                    # /repos/{repo}/pulls?state=all
                    if len(rest) == 1 and rest[0] == "pulls":
                        items = [_gh_pr(e, repo)
                                 for e in owner.prs.get(repo, [])]
                        self._send_json(200, items)
                        return
                    # /repos/{repo}/commits/{sha}/check-runs
                    if (len(rest) == 3 and rest[0] == "commits"
                            and rest[2] == "check-runs"):
                        sha = rest[1]
                        runs = []
                        for entry in owner.prs.get(repo, []):
                            if entry.get("head_sha") == sha:
                                runs = entry.get("check_runs", [])
                                break
                        self._send_json(200, {
                            "total_count": len(runs),
                            "check_runs": [{"status": r.get("status", "completed"),
                                            "conclusion": r.get("conclusion",
                                                                 "success")}
                                           for r in runs],
                        })
                        return
                # /search/issues?q=...
                if segs and segs[0] == "search" and segs[1] == "issues":
                    q = urllib.parse.parse_qs(parts.query).get("q", [""])[0]
                    key = q.removeprefix('is:pr in:title,body "').removesuffix('"')
                    items = []
                    for repo, entries in owner.prs.items():
                        for entry in entries:
                            text = (entry.get("title", "") + " " +
                                    entry.get("body", ""))
                            if key in text:
                                items.append({
                                    **_gh_pr(entry, repo),
                                    "repository_url": f"{owner.base_url}/repos/{repo}",
                                    "pull_request": {},
                                })
                    page_size = int(urllib.parse.parse_qs(parts.query).get("per_page", [30])[0])
                    self._send_json(200, {"total_count": len(items),
                                          "incomplete_results": False,
                                          "items": items[:page_size]})
                    return
                self.send_response(404)
                self.end_headers()

            def log_message(self, *args):
                pass

        return Handler
