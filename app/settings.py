"""Operator-managed integration settings kept in the application data volume."""

from __future__ import annotations

import base64
import fcntl
import hashlib
import hmac
import json
import os
import re
import tempfile
from html import escape
from pathlib import Path

from app import github, jira, release

JIRA_SITES = tuple("https://" + host for host in reversed(release.JIRA_HOSTS))
GITHUB_API = "https://api.github.com"
REPOSITORY = re.compile(r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9_.-]+")


class IntegrationSettings:
    def __init__(self, data_dir: str):
        self.path = Path(data_dir) / "integration-settings.json"

    def _load(self) -> dict:
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except FileNotFoundError:
            return {}

    def credentials(self):
        """Return the Basic challenge value and CSRF token, or disable admin."""
        password = os.environ.get("FA_ADMIN_PASSWORD")
        if password is None:
            path = self.path.with_name("admin-password")
            try:
                if path.stat().st_mode & 0o077:
                    return None
                password = path.read_text(encoding="utf-8").rstrip("\r\n")
            except OSError:
                return None
        if len(password) < 24:
            return None
        secret = password.encode()
        credentials = base64.b64encode(b"admin:" + secret)
        csrf = hmac.new(secret, b"feature-atlas:integration-settings", hashlib.sha256)
        return credentials, csrf.hexdigest()

    def clients(self, default_jira, default_github):
        saved = self._load()
        jira_config = saved.get("jira")
        github_config = saved.get("github")
        return (
            jira.JiraClient(**jira_config) if jira_config else default_jira,
            github.GithubClient(**github_config) if github_config else default_github,
        )

    def save(self, source: str, form: dict, defaults: tuple) -> None:
        if source not in ("jira", "github"):
            raise ValueError("Select Jira or GitHub.")
        with self.path.with_name(".integration-settings.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            updated = self._load()
            if form.get("action") == "reset":
                updated.pop(source, None)
            elif form.get("action") != "save":
                raise ValueError("Unknown settings action.")
            elif source == "jira":
                previous = updated.get("jira", vars(defaults[0]))
                base_url = form.get("base_url", "").strip().rstrip("/")
                user = form.get("user", "").strip()
                token = form.get("token", "").strip()
                if base_url not in JIRA_SITES:
                    raise ValueError("Select a supported Jira URL.")
                if not user or len(user) > 254 or ":" in user or not user.isprintable():
                    raise ValueError("Enter a valid Jira username.")
                if not token and (base_url, user) == (previous["base_url"], previous["user"]):
                    token = previous.get("token")
                if not token:
                    raise ValueError("Enter a token for this Jira site and user.")
                updated["jira"] = {"base_url": base_url, "user": user, "token": token}
            else:
                previous = updated.get("github", vars(defaults[1]))
                repos = github.parse_repos(form.get("repos"))
                if not repos or any(not REPOSITORY.fullmatch(repo) or repo.split("/")[1] in (".", "..") for repo in repos):
                    raise ValueError("Enter allowed repositories as a comma-separated list of owner/name pairs.")
                token = form.get("token", "").strip()
                if not token and previous["api_url"] == GITHUB_API:
                    token = previous.get("token")
                if not token:
                    raise ValueError("Enter a read-only GitHub token.")
                updated["github"] = {"api_url": GITHUB_API, "repos": repos, "token": token}
            if source in updated:
                token = updated[source]["token"]
                if len(token) > 4096 or not token.isascii() or not token.isprintable():
                    raise ValueError("Enter a valid token.")
            # NamedTemporaryFile creates the file with mode 0600. Replace it
            # atomically so concurrent refreshes never see a partial change.
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=self.path.parent,
                                             prefix=".integrations-", delete=False) as pending:
                temporary = Path(pending.name)
                try:
                    json.dump(updated, pending)
                    pending.flush()
                    os.fsync(pending.fileno())
                    os.replace(temporary, self.path)
                finally:
                    temporary.unlink(missing_ok=True)

    @staticmethod
    def save_refresh(storage, form):
        if form["source"] == "schedule":
            values = []
            for name in ("jira", "github"):
                raw = form.get(name + "_minutes", "")
                if not re.fullmatch(r"[0-9]{1,4}", raw) or not 1 <= int(raw) <= 1440:
                    raise ValueError("Enter whole minutes from 1 to 1440 for both intervals.")
                values.append(int(raw))
            storage.set_refresh_schedule(*values)
        else:
            rid = form.get("release", "")
            if not re.fullmatch(r"[1-9][0-9]{0,17}", rid) or not storage.get_release(int(rid)):
                raise ValueError("Select an existing release.")
            if form.get("action") not in ("pause", "resume"):
                raise ValueError("Select Pause or Resume.")
            storage.set_pr_paused(int(rid), form["action"] == "pause")

    def render(self, prefix: str, csrf: str, clients: tuple, *, intervals, releases,
               saved=False, error="") -> bytes:
        jira_client, github_client = clients
        prefix = escape(prefix)
        site_options = "".join(
            f'<option value="{site}"{" selected" if jira_client.base_url == site else ""}>{site}</option>'
            for site in JIRA_SITES
        )
        notice = (f'<p class="error" role="alert">{escape(error)}</p>' if error else
                  '<p role="status">Settings saved.</p>' if saved else "")
        rows = []
        for rel in reversed(releases):
            paused = rel["pr_paused"]
            action = "resume" if paused else "pause"
            name = escape(rel["name"])
            rows.append(f"""<form class="release-policy" method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="pr_updates">
<input type="hidden" name="release" value="{rel['id']}">
<div><a href="{prefix}/?release={rel['id']}">{name}</a>
<small>Branch Cut · {escape(rel['branch_cut'])}</small></div>
<span class="policy-state">{'Paused' if paused else 'Enabled'}</span>
<button type="submit" class="btn" name="action" value="{action}" aria-label="{action.title()} PR updates for {name}">{action.title()}</button>
</form>""")
        jira_minutes, github_minutes = (max(1, round(intervals[key] / 60)) for key in ("jira", "github"))
        jira_status = "Token configured" if jira_client.token else "No token configured"
        github_status = "Token configured" if github_client.token else "No token configured"
        return f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Integrations · Feature Atlas</title><link rel="stylesheet" href="{prefix}/static/app.css"></head>
<body><header class="app-header"><a class="brand" href="{prefix}/">Feature Atlas</a>
<a class="btn" href="{prefix}/">All releases</a></header>
<main class="settings"><h1>Settings</h1>
{notice}
<section class="settings-panel" aria-labelledby="schedule-title"><h2 id="schedule-title">Automatic refresh</h2>
<p>Set the interval for each source across all releases. Manual refresh runs immediately.</p>
<form method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="schedule">
<div class="intervals">
<div class="field"><label for="jira-minutes">Jira issues · minutes</label>
<input id="jira-minutes" type="number" min="1" max="1440" name="jira_minutes" value="{jira_minutes}" required></div>
<div class="field"><label for="github-minutes">GitHub PRs · minutes</label>
<input id="github-minutes" type="number" min="1" max="1440" name="github_minutes" value="{github_minutes}" required></div>
</div><button class="btn primary" type="submit">Save intervals</button>
</form></section>
<section class="settings-panel" aria-labelledby="pr-updates"><h2 id="pr-updates">PR updates by release</h2>
<p>Pause GitHub lookups, including reviews and CI. Jira keeps refreshing and saved PRs stay visible.</p>
{''.join(rows) or '<p>Create a release to manage PR updates.</p>'}
</section>
<h2>Integrations</h2>
<p>Save Jira and GitHub separately. Changes apply to all releases. Use read-only credentials.</p>
<section class="settings-panel" aria-labelledby="jira-settings"><h2 id="jira-settings">Jira</h2><p>{jira_status}</p>
<form method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="jira">
<div class="field"><label for="jira-site">Jira site</label>
<select id="jira-site" name="base_url">{site_options}</select></div>
<div class="field"><label for="jira-user">Jira username or email</label>
<input id="jira-user" name="user" value="{escape(jira_client.user or '')}" maxlength="254" required></div>
<div class="field"><label for="jira-token">Jira token (leave blank to keep the current token)</label>
<input id="jira-token" type="password" name="token" autocomplete="new-password" maxlength="4096"></div>
<button type="submit" class="btn primary" name="action" value="save">Save Jira</button>
<button type="submit" class="btn" name="action" value="reset" formnovalidate>Use Jira environment settings</button>
</form></section>
<section class="settings-panel" aria-labelledby="github-settings"><h2 id="github-settings">GitHub</h2><p>{github_status}</p>
<form method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="github">
<div class="field"><label for="github-repos">Allowed repositories (owner/name, comma-separated)</label>
<input id="github-repos" name="repos" value="{escape(', '.join(github_client.repos))}" required></div>
<div class="field"><label for="github-token">GitHub token (leave blank to keep the current token)</label>
<input id="github-token" type="password" name="token" autocomplete="new-password" maxlength="4096"></div>
<button type="submit" class="btn primary" name="action" value="save">Save GitHub</button>
<button type="submit" class="btn" name="action" value="reset" formnovalidate>Use GitHub environment settings</button>
</form></section>
<p><a href="{prefix}/">Back to releases</a></p></main></body></html>""".encode()
