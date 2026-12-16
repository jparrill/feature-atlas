"""Read-only Jira REST client (server-side only).

Credentials come from the environment (JIRA_BASE_URL, JIRA_USER,
JIRA_TOKEN). They are never returned to the browser or logged: the client
strips any Authorization header from logged data and only exposes sanitized
issue summaries.
"""

from __future__ import annotations

import json
import os
import urllib.error
import urllib.parse
import urllib.request


class JiraError(Exception):
    """Recoverable verification error: message is safe to show to the user."""

    def __init__(self, message: str):
        super().__init__(message)
        self.message = message


class JiraClient:
    def __init__(self, base_url: str | None = None, user: str | None = None,
                 token: str | None = None, timeout: float = 10.0):
        self.base_url = (base_url or os.environ.get("JIRA_BASE_URL") or "").rstrip("/")
        self.user = user if user is not None else os.environ.get("JIRA_USER")
        self.token = token if token is not None else os.environ.get("JIRA_TOKEN")
        self.timeout = timeout

    def fetch_issue(self, key: str) -> dict:
        """Fetch a single issue; returns sanitized {key,title,status,url}.

        Raises JiraError with a user-safe message on any failure.
        """
        if not self.base_url:
            raise JiraError("Jira no está configurado (JIRA_BASE_URL ausente)")
        url = f"{self.base_url}/rest/api/2/issue/{urllib.parse.quote(key)}"
        req = urllib.request.Request(url)
        if self.user and self.token:
            import base64
            raw = f"{self.user}:{self.token}".encode()
            req.add_header("Authorization", "Basic " + base64.b64encode(raw).decode())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise JiraError(f"Jira respondió {exc.code} para {key}") from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise JiraError(f"No se pudo conectar con Jira: {type(exc).__name__}") from exc
        fields = data.get("fields", {})
        status = (fields.get("status") or {}).get("name") or "Desconocido"
        return {
            "key": data.get("key", key),
            "title": fields.get("summary") or "",
            "status": status,
            "url": data.get("self") or f"{self.base_url}/browse/{key}",
        }

    def fetch_full(self, key: str) -> dict:
        """Fetch a full issue for scope discovery.

        Returns the internal issue shape used by :mod:`app.scope`:
        ``{key,title,status,type,url,parent,links,target_versions}``.
        ``parent`` is the formal hierarchy parent key (``fields.parent.key``);
        ``links`` carries the explicit issue links with their relation name
        and direction; ``target_versions`` is the release-target field (or
        None when absent from the response, which scope treats as
        unverifiable rather than empty).

        Raises JiraError with a user-safe message on any failure.
        """
        if not self.base_url:
            raise JiraError("Jira no está configurado (JIRA_BASE_URL ausente)")
        url = f"{self.base_url}/rest/api/2/issue/{urllib.parse.quote(key)}"
        req = urllib.request.Request(url)
        if self.user and self.token:
            import base64
            raw = f"{self.user}:{self.token}".encode()
            req.add_header("Authorization", "Basic " + base64.b64encode(raw).decode())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise JiraError(f"Jira respondió {exc.code} para {key}") from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise JiraError(f"No se pudo conectar con Jira: {type(exc).__name__}") from exc
        fields = data.get("fields", {})
        status = (fields.get("status") or {}).get("name") or "Desconocido"
        issue_type = (fields.get("issuetype") or {}).get("name")
        parent = (fields.get("parent") or {}).get("key")
        links = []
        for ln in fields.get("issuelinks") or []:
            # When the link is outgoing, the other issue is outwardIssue;
            # when incoming, it is inwardIssue.
            other = ln.get("outwardIssue") or ln.get("inwardIssue")
            if not other or not other.get("key"):
                raise JiraError("Enlace Jira incompleto")
            links.append({
                "key": other.get("key"),
                "name": (ln.get("type") or {}).get("name"),
                "outgoing": bool(ln.get("outwardIssue")),
            })
        # Target release field (customfield_10855 "Target Version", array).
        # Absent from the response => unverifiable, not an empty list.
        tv = fields.get("customfield_10855")
        target_versions = None
        if isinstance(tv, list):
            target_versions = [
                v.get("name") for v in tv
                if isinstance(v, dict) and v.get("name")
            ] or []
        # Development links (customfield_10212): explicit references to
        # pull requests, as {"repo": "owner/name", "number": N}.
        dev = fields.get("customfield_10212")
        dev_links = []
        if isinstance(dev, list):
            for d in dev:
                if isinstance(d, dict) and d.get("repo") and d.get("number") is not None:
                    dev_links.append({"repo": d["repo"],
                                      "number": int(d["number"])})
        return {
            "key": data.get("key", key),
            "title": fields.get("summary") or "",
            "status": status,
            "type": issue_type,
            "url": data.get("self") or f"{self.base_url}/browse/{key}",
            "parent": parent,
            "links": links,
            "links_read": isinstance(fields.get("issuelinks"), list),
            "dev_read": isinstance(dev, list) and len(dev_links) == len(dev),
            "target_versions": target_versions,
            "dev_links": dev_links,
        }

    def list_children(self, key: str) -> list[str]:
        """Return the keys of the formal hierarchy children of ``key``.

        Reject truncated searches rather than inferring removal.
        """
        if not self.base_url:
            raise JiraError("Jira no está configurado (JIRA_BASE_URL ausente)")
        url = (f"{self.base_url}/rest/api/2/search?jql="
               + urllib.parse.quote(f'parent = "{key}"')
               + "&fields=key&maxResults=200")
        req = urllib.request.Request(url)
        if self.user and self.token:
            import base64
            raw = f"{self.user}:{self.token}".encode()
            req.add_header("Authorization", "Basic " + base64.b64encode(raw).decode())
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:
                data = json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            raise JiraError(f"Jira respondió {exc.code} al buscar hijos de {key}") from exc
        except (urllib.error.URLError, OSError, ValueError) as exc:
            raise JiraError(f"No se pudo conectar con Jira: {type(exc).__name__}") from exc
        keys = [i["key"] for i in data["issues"] if i.get("key")]
        if data.get("startAt", 0) or data.get("total") != len(set(keys)) or len(keys) != len(data["issues"]):
            raise JiraError("Cobertura incompleta de hijos")
        return keys

    def fetch_references(self, keys: list[str]) -> list[dict]:
        """Fetch all references; per-key failures are recorded, not fatal."""
        results = []
        for key in keys:
            try:
                results.append(self.fetch_issue(key))
            except JiraError as exc:
                results.append({"key": key, "title": None, "status": None,
                                "url": None, "error": exc.message})
        return results
