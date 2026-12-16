"""Read-only GitHub REST client (server-side only).

Credentials come from application settings or the server environment. They
are never returned to the browser or logged: only sanitized PR summaries are
exposed. All queries are GET-only; the client never mutates GitHub state.

GitHub controls repository access through the configured credentials.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

from app.pr import pr_references_keys


_REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")


class GithubError(Exception):
    """Recoverable verification error: message is safe to show to the user."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


def _valid_repository(repo: str) -> bool:
    return (isinstance(repo, str) and bool(_REPOSITORY.fullmatch(repo))
            and repo.split("/")[1] not in (".", ".."))


def _canonical_url(repo: str, number: int, api: str) -> str:
    return f"{api.rstrip('/')}/repos/{repo}/pulls/{number}"


def _pr_state(pr: dict) -> str:
    """Map a GitHub PR to the four public states.

    ``draft`` takes precedence over ``open``; a merged PR is ``merged``
    regardless of its open/closed flag; everything else closed is
    ``closed`` (closed without merging).
    """
    if pr.get("draft"):
        return "draft"
    if pr.get("merged_at"):
        return "merged"
    if pr.get("state") == "open":
        return "open"
    return "closed"


def _checks_summary(checks: object) -> dict:
    """Summarize the check-runs aggregate; None means not queried."""
    if not isinstance(checks, dict):
        return None
    return {
        "total": checks.get("total_count"),
        "completed": checks.get("completed_count"),
        "statuses": {k: checks.get(k) for k in
                     ("success", "failure", "neutral", "pending",
                      "cancelled", "skipped", "stale") if k in checks},
    }


def _review_state(pr: dict) -> dict:
    """Review signal: latest review decision, or None when not available."""
    decision = pr.get("review_decision")
    return {
        "decision": decision or None,
        "comments": pr.get("review_comments"),
    }


class GithubClient:
    def __init__(self, api_url: str | None = None, token: str | None = None,
                 timeout: float = 10.0):
        self.api_url = (api_url or os.environ.get("GITHUB_API_URL") or "").rstrip("/")
        self.token = token if token is not None else os.environ.get("GITHUB_TOKEN")
        self.timeout = timeout

    def _repository_url(self, repo: str) -> str:
        if not self.api_url:
            raise GithubError("GitHub is not configured (missing GITHUB_API_URL)")
        if not _valid_repository(repo):
            raise GithubError("Invalid GitHub repository identifier")
        return f"{self.api_url}/repos/{repo}"

    def _request(self, url: str) -> dict:
        req = urllib.request.Request(url)
        req.add_header("Accept", "application/vnd.github+json")
        if self.token:
            req.add_unredirected_header("Authorization", "Bearer " + self.token)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise GithubError(f"GitHub returned {exc.code}") from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise GithubError(f"Could not connect to GitHub: {type(exc).__name__}") from exc

    def fetch_pr(self, repo: str, number: int) -> dict | None:
        """Fetch one PR; returns a sanitized PR dict or None for 404.

        GitHub masks inaccessible PRs as 404, so None means unavailable.
        Other failures raise GithubError.
        """
        url = f"{self._repository_url(repo)}/pulls/{number}"
        try:
            data = self._request(url)
        except GithubError as exc:
            if exc.message.endswith(" 404"):
                return None
            raise
        return {
            "repo": repo,
            "number": data.get("number", number),
            "title": data.get("title") or "",
            "body": data.get("body") or "",
            "state": _pr_state(data),
            "url": data.get("html_url") or _canonical_url(repo, number, ""),
            "base_ref": (data.get("base") or {}).get("ref"),
            "head_ref": (data.get("head") or {}).get("ref"),
            "head_sha": (data.get("head") or {}).get("sha"),
            "review_decision": data.get("review_decision"),
            "review_comments": data.get("review_comments"),
            "merged": bool(data.get("merged_at")),
            "draft": bool(data.get("draft")),
            "mergeable": data.get("mergeable"),
            "mergeable_state": data.get("mergeable_state"),
            "created_at": data.get("created_at"),
            "updated_at": data.get("updated_at"),
            "closed_at": data.get("closed_at"),
            "merged_at": data.get("merged_at"),
            "user": (data.get("user") or {}).get("login"),
            "assignees": [u["login"] for u in data.get("assignees") or [] if u.get("login")],
            "requested_reviewers": [u["login"] for u in data.get("requested_reviewers") or []
                                    if u.get("login")],
            "additions": data.get("additions"),
            "deletions": data.get("deletions"),
            "changed_files": data.get("changed_files"),
        }

    def search_prs(self, key: str) -> tuple[list[dict], bool]:
        """Search across repositories visible to GitHub for a Jira key.

        Use one bounded query per key. A failed, truncated or incomplete
        response cannot establish absence.
        """
        if not self.api_url:
            raise GithubError("GitHub is not configured (missing GITHUB_API_URL)")
        query = urllib.parse.urlencode({"q": f'is:pr in:title,body "{key}"', "per_page": 30})
        data = self._request(f"{self.api_url}/search/issues?{query}")
        items = data.get("items") if isinstance(data, dict) else None
        if not isinstance(items, list):
            return [], False
        complete = not data.get("incomplete_results") and data.get("total_count") == len(items)
        out: list[dict] = []
        for item in items:
            if not isinstance(item, dict):
                complete = False
                continue
            # Use only the identifier. All requests still go to the configured API.
            repo_url = item.get("repository_url")
            repo = repo_url.partition("/repos/")[2] if isinstance(repo_url, str) else ""
            number = item.get("number")
            if (not _valid_repository(repo) or type(number) is not int or number < 1
                    or "pull_request" not in item):
                complete = False
                continue
            if key in pr_references_keys(item):
                out.append(_sanitize(item, repo))
        return out, complete

    def checks(self, repo: str, number: int, pr=None) -> dict | None:
        """Check-runs aggregate for a PR head commit; None when not queried.

        A failed or unauthorized query returns None (not available), never an
        empty "all good" signal.
        """
        repo_url = self._repository_url(repo)
        pr = pr or self.fetch_pr(repo, number)
        if pr is None or not pr.get("head_sha"):
            return None
        url = (f"{repo_url}/commits/"
               + urllib.parse.quote(pr["head_sha"]) + "/check-runs?per_page=100")
        try:
            data = self._request(url)
        except GithubError:
            return None
        if data.get("total_count") != len(data.get("check_runs", [])):
            return None
        return _checks_summary({
            "total_count": data.get("total_count", 0),
            "completed_count": sum(1 for r in data.get("check_runs", [])
                                   if r.get("status") == "completed"),
            "success": sum(1 for r in data.get("check_runs", [])
                           if (r.get("conclusion") or "") == "success"),
            "failure": sum(1 for r in data.get("check_runs", [])
                           if (r.get("conclusion") or "") in
                           ("failure", "timed_out", "action_required")),
            "pending": sum(1 for r in data.get("check_runs", [])
                           if r.get("status") != "completed"),
        })

    def reviews(self, repo: str, number: int, pr=None) -> dict | None:
        """Report individual reviews without inferring an overall approval."""
        repo_url = self._repository_url(repo)
        pr = pr or self.fetch_pr(repo, number)
        if pr is None:
            return None
        review = _review_state(pr)
        try:
            rows = self._request(f"{repo_url}/pulls/{number}/reviews?per_page=100")
        except GithubError:
            return None
        if not isinstance(rows, list) or len(rows) >= 100:
            return None
        review["latest"] = {r["user"]["login"]: r["state"] for r in rows
                            if (r.get("user") or {}).get("login") and r.get("state")}
        return review

    def full(self, repo: str, number: int) -> dict:
        """Fetch a PR plus its available review/CI/conflict signals.

        Missing signals stay None: they are never presented as satisfied.
        """
        pr = self.fetch_pr(repo, number)
        if pr is None:
            return {}
        pr["checks"] = self.checks(repo, number, pr)
        pr["review"] = self.reviews(repo, number, pr)
        pr["conflict"] = _conflict(pr.get("mergeable"),
                                   pr.get("mergeable_state"))
        return pr


def _sanitize(data: dict, repo: str) -> dict:
    return {
        "repo": repo,
        "number": data.get("number"),
        "title": data.get("title") or "",
        "body": data.get("body") or "",
        "state": _pr_state(data),
        "url": data.get("html_url") or "",
        "base_ref": (data.get("base") or {}).get("ref"),
        "head_ref": (data.get("head") or {}).get("ref"),
        "merged": bool(data.get("merged_at")),
        "draft": bool(data.get("draft")),
        "mergeable": data.get("mergeable"),
        "mergeable_state": data.get("mergeable_state"),
        "created_at": data.get("created_at"),
        "updated_at": data.get("updated_at"),
        "closed_at": data.get("closed_at"),
        "merged_at": data.get("merged_at"),
        "user": (data.get("user") or {}).get("login"),
        "additions": data.get("additions"),
        "deletions": data.get("deletions"),
        "changed_files": data.get("changed_files"),
        "head_sha": (data.get("head") or {}).get("sha"),
    }


def _conflict(mergeable, mergeable_state) -> bool | None:
    """Conflict signal: True when the PR cannot merge, None when unknown."""
    if mergeable is True:
        return False
    if mergeable is False:
        return True
    if mergeable_state in ("dirty",):
        return True
    if mergeable_state in ("clean",):
        return False
    return None
