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
            raise ValueError("Selecciona Jira o GitHub.")
        with self.path.with_name(".integration-settings.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            updated = self._load()
            if form.get("action") == "reset":
                updated.pop(source, None)
            elif form.get("action") != "save":
                raise ValueError("Acción de configuración desconocida.")
            elif source == "jira":
                previous = updated.get("jira", vars(defaults[0]))
                base_url = form.get("base_url", "").strip().rstrip("/")
                user = form.get("user", "").strip()
                token = form.get("token", "").strip()
                if base_url not in JIRA_SITES:
                    raise ValueError("Selecciona una URL de Jira admitida.")
                if not user or len(user) > 254 or ":" in user or not user.isprintable():
                    raise ValueError("Introduce un usuario de Jira válido.")
                if not token and (base_url, user) == (previous["base_url"], previous["user"]):
                    token = previous.get("token")
                if not token:
                    raise ValueError("Introduce un token para este sitio y usuario de Jira.")
                updated["jira"] = {"base_url": base_url, "user": user, "token": token}
            else:
                previous = updated.get("github", vars(defaults[1]))
                repos = github.parse_repos(form.get("repos"))
                if not repos or any(not REPOSITORY.fullmatch(repo) or repo.split("/")[1] in (".", "..") for repo in repos):
                    raise ValueError("Introduce los repositorios permitidos como owner/name, separados por comas.")
                token = form.get("token", "").strip()
                if not token and previous["api_url"] == GITHUB_API:
                    token = previous.get("token")
                if not token:
                    raise ValueError("Introduce un token de GitHub de solo lectura.")
                updated["github"] = {"api_url": GITHUB_API, "repos": repos, "token": token}
            if source in updated:
                token = updated[source]["token"]
                if len(token) > 4096 or not token.isascii() or not token.isprintable():
                    raise ValueError("Introduce un token válido.")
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

    def render(self, prefix: str, csrf: str, clients: tuple, *, saved=False, error="") -> bytes:
        jira_client, github_client = clients
        prefix = escape(prefix)
        site_options = "".join(
            f'<option value="{site}"{" selected" if jira_client.base_url == site else ""}>{site}</option>'
            for site in JIRA_SITES
        )
        notice = (f'<p class="error" role="alert">{escape(error)}</p>' if error else
                  '<p role="status">Cambios guardados. Se aplicarán en la próxima actualización.</p>' if saved else "")
        jira_status = "Token configurado" if jira_client.token else "Sin token"
        github_status = "Token configurado" if github_client.token else "Sin token"
        return f"""<!doctype html>
<html lang="es"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Integraciones · Feature Atlas</title><link rel="stylesheet" href="{prefix}/static/app.css"></head>
<body><header class="app-header"><a class="brand" href="{prefix}/">Feature Atlas</a></header>
<main><h1>Configuración</h1>
<p>Guarda Jira y GitHub por separado. Los cambios se aplican a todas las releases. Usa credenciales de solo lectura.</p>
{notice}
<section class="settings-panel" aria-labelledby="jira-settings"><h2 id="jira-settings">Jira</h2><p>{jira_status}</p>
<form method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="jira">
<div class="field"><label for="jira-site">Sitio de Jira</label>
<select id="jira-site" name="base_url">{site_options}</select></div>
<div class="field"><label for="jira-user">Usuario o correo de Jira</label>
<input id="jira-user" name="user" value="{escape(jira_client.user or '')}" maxlength="254" required></div>
<div class="field"><label for="jira-token">Token de Jira (en blanco para conservarlo)</label>
<input id="jira-token" type="password" name="token" autocomplete="new-password" maxlength="4096"></div>
<button type="submit" class="btn primary" name="action" value="save">Guardar Jira</button>
<button type="submit" class="btn" name="action" value="reset" formnovalidate>Usar entorno para Jira</button>
</form></section>
<section class="settings-panel" aria-labelledby="github-settings"><h2 id="github-settings">GitHub</h2><p>{github_status}</p>
<form method="post" action="{prefix}/admin/settings">
<input type="hidden" name="csrf" value="{csrf}"><input type="hidden" name="source" value="github">
<div class="field"><label for="github-repos">Repositorios permitidos, separados por comas</label>
<input id="github-repos" name="repos" value="{escape(', '.join(github_client.repos))}" required></div>
<div class="field"><label for="github-token">Token de GitHub (en blanco para conservarlo)</label>
<input id="github-token" type="password" name="token" autocomplete="new-password" maxlength="4096"></div>
<button type="submit" class="btn primary" name="action" value="save">Guardar GitHub</button>
<button type="submit" class="btn" name="action" value="reset" formnovalidate>Usar entorno para GitHub</button>
</form></section>
<p><a href="{prefix}/">Volver a la release</a></p></main></body></html>""".encode()
