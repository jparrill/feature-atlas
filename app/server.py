"""Feature Atlas HTTP server (Python standard library only).

Listens on 0.0.0.0:8080. All routes (pages, static assets, API) are served
under the configurable application prefix from the FACTORY_APP_PATH
environment variable (e.g. "/portal"), always with leading/trailing slash
normalized to "/...".
"""

from __future__ import annotations

import datetime
import json
import logging
import os
import re
import threading
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app import jira, release
from app.storage import Storage

log = logging.getLogger("feature-atlas")

STATIC_DIR = Path(__file__).resolve().parent / "static"

DEFAULT_DB = os.environ.get("FA_DATA_DIR", "/var/lib/feature-atlas")


def normalize_prefix(raw: str | None) -> str:
    raw = (raw or "").strip()
    if not raw:
        return ""
    if not raw.startswith("/"):
        raw = "/" + raw
    if raw.endswith("/"):
        raw = raw.rstrip("/")
    return raw


def today_str() -> str:
    return datetime.date.today().isoformat()


def build_project_data(release_row: dict | None, items: list[dict]) -> dict:
    if release_row is None:
        return {"release": None, "header": None, "items": [], "sync": {"state": "idle"}}
    header = release.project_header(release_row, today=today_str())
    errors = [i for i in items if i.get("error")]
    ok = [i for i in items if not i.get("error")]
    if ok and not errors:
        state = "ok"
    elif ok and errors:
        state = "partial"
    elif errors:
        state = "error"
    else:
        state = "syncing"
    return {
        "release": release_row,
        "header": header,
        "items": items,
        "sync": {"state": state,
                 "synced_at": next((i["synced_at"] for i in items if i.get("synced_at")), None)},
    }


PAGE = """<!doctype html>
<html lang="es">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Feature Atlas</title>
<link rel="stylesheet" href="{prefix}/static/app.css">
</head>
<body>
<header class="app-header">
  <a class="brand" href="{prefix}/">Feature Atlas</a>
  <button id="new-project" type="button" class="btn">Nueva release</button>
</header>
<main>
  <section id="project-form" hidden>
    <h2 id="project-form-title">Nueva release</h2>
    <form id="release-form" action="{prefix}/api/releases" method="post" novalidate>
      <div class="field">
        <label for="f-name">Nombre o versión de la release</label>
        <input id="f-name" name="name" type="text" autocomplete="off">
        <p class="error" data-error-for="name" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-branch-cut">Branch Cut (fecha límite)</label>
        <input id="f-branch-cut" name="branch_cut" type="date">
        <p class="error" data-error-for="branch_cut" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-feature-freeze">Feature Freeze (opcional)</label>
        <input id="f-feature-freeze" name="feature_freeze" type="date">
        <p class="error" data-error-for="feature_freeze" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-code-freeze">Code Freeze (opcional)</label>
        <input id="f-code-freeze" name="code_freeze" type="date">
        <p class="error" data-error-for="code_freeze" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-references">OCPSTRAT (clave o URL de Jira, una por línea)</label>
        <textarea id="f-references" name="references" rows="4"
                  placeholder="OCPSTRAT-4135&#10;https://jira.svc.redhat.com/browse/OCPSTRAT-9"></textarea>
        <p class="error" data-error-for="references" role="alert" hidden></p>
      </div>
      <button type="submit" class="btn primary">Crear release</button>
    </form>
  </section>
  <section id="project-view" hidden>
    <header id="project-header" class="project-header">
      <h1 id="release-name"></h1>
      <dl class="milestones">
        <div><dt>Branch Cut</dt><dd id="m-branch-cut"></dd></div>
        <div><dt>Próximo hito</dt><dd id="m-next"></dd></div>
        <div><dt>Días</dt><dd id="m-days"></dd></div>
        <div><dt>Procedencia</dt><dd id="m-source">manual</dd></div>
      </dl>
      <p id="milestone-list"></p>
    </header>
    <section aria-labelledby="sync-title">
      <h2 id="sync-title">Iniciativas</h2>
      <p id="sync-state" role="status"></p>
      <ul id="initiatives" class="initiatives"></ul>
      <button id="retry-sync" type="button" class="btn" hidden>Reintentar consulta</button>
    </section>
  </section>
  <section id="empty-state">
    <p>No hay ninguna release configurada todavía.</p>
    <button id="empty-new" type="button" class="btn primary">Crear una release</button>
  </section>
</main>
<script>window.APP_PREFIX = {json_prefix};</script>
<script src="{prefix}/static/app.js"></script>
</body>
</html>
"""


class FeatureAtlasHandler(BaseHTTPRequestHandler):
    server_version = "FeatureAtlas/0.1"
    prefix = ""
    storage: Storage | None = None
    jira_client: jira.JiraClient | None = None
    sync_lock = threading.Lock()

    # --- routing -------------------------------------------------------
    def do_GET(self):
        path = self._rel_path()
        if path is None:
            self._not_found()
            return
        full = urllib.parse.urlsplit(self.path).path
        if path == "/api/status":
            self._status()
        elif path == "/api/projects":
            self._projects()
        elif full.startswith(self.prefix + "/static/"):
            self._static()
        elif path == "/":
            self._page()
        else:
            self._not_found()

    def do_POST(self):
        path = self._rel_path()
        if path == "/api/releases":
            self._create_release()
            return
        if path == "/api/retry":
            self._retry()
            return
        self._not_found()

    # --- helpers -------------------------------------------------------
    def _rel_path(self) -> str:
        parsed = urllib.parse.urlsplit(self.path)
        path = parsed.path
        if self.prefix:
            if not path.startswith(self.prefix):
                return None
            path = path[len(self.prefix):] or "/"
        return path

    def _send(self, code: int, body: bytes, content_type: str):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8")

    def _not_found(self):
        self._json(404, {"error": "no encontrado"})

    def _page(self):
        html = PAGE.format(prefix=self.prefix, json_prefix=json.dumps(self.prefix))
        self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")

    def _static(self):
        path = urllib.parse.urlsplit(self.path).path
        rel = path[len(self.prefix + "/static/"):]
        if not rel or ".." in rel or rel.startswith("/"):
            self._not_found()
            return
        target = (STATIC_DIR / rel).resolve()
        if not str(target).startswith(str(STATIC_DIR.resolve())) or not target.is_file():
            self._not_found()
            return
        ctype = "text/css; charset=utf-8" if target.suffix == ".css" else "application/javascript; charset=utf-8"
        self._send(200, target.read_bytes(), ctype)

    # --- API -----------------------------------------------------------
    def _status(self):
        rel = self.storage.latest_release()
        self._json(200, {
            "status": "ok",
            "version": "0.1.0",
            "app_path": self.prefix,
            "releases": 1 if rel else 0,
            "jira_configured": bool(self.jira_client and self.jira_client.base_url),
            "time": datetime.datetime.now(datetime.UTC).isoformat(),
        })

    def _projects(self):
        rel = self.storage.latest_release()
        items = self.storage.sync_items(rel["id"]) if rel else []
        self._json(200, build_project_data(rel, items))

    def _read_form(self) -> dict:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length).decode("utf-8")
        parsed = urllib.parse.parse_qs(raw)
        return {k: (v[0] if v else "") for k, v in parsed.items()}

    def _create_release(self):
        form = self._read_form()
        refs_raw = (form.get("references") or "").strip()
        refs = [ln.strip() for ln in refs_raw.splitlines() if ln.strip()]
        out = release.validate_release(
            form.get("name", ""), form.get("branch_cut", ""),
            form.get("feature_freeze", ""), form.get("code_freeze", ""), refs)
        if out["value"] is None:
            self._json(400, {"errors": out["errors"]})
            return
        # persist BEFORE discovery: survives restarts even if Jira is down
        release_id = self.storage.create_release(out["value"])
        try:
            items = self.jira_client.fetch_references(
                [r["key"] for r in out["value"]["references"]])
        except Exception as exc:  # noqa: BLE001 - discovery must never lose the config
            log.warning("initial sync failed: %s", type(exc).__name__)
            items = [{"key": r["key"], "title": None, "status": None, "url": None,
                      "error": f"No se pudo conectar con Jira: {type(exc).__name__}"}
                     for r in out["value"]["references"]]
        self.storage.save_sync_items(release_id, items)
        rel = self.storage.get_release(release_id)
        self._json(201, build_project_data(rel, items))

    def _retry(self):
        rel = self.storage.latest_release()
        if rel is None:
            self._json(404, {"error": "no hay release"})
            return
        with self.sync_lock:
            try:
                items = self.jira_client.fetch_references(
                    [r["key"] for r in rel["references"]])
            except Exception as exc:  # noqa: BLE001
                items = [{"key": r["key"], "title": None, "status": None, "url": None,
                          "error": f"No se pudo conectar con Jira: {type(exc).__name__}"}
                         for r in rel["references"]]
        self.storage.save_sync_items(rel["id"], items)
        self._json(200, build_project_data(self.storage.get_release(rel["id"]), items))

    def log_message(self, fmt, *args):
        # No request data that could carry credentials goes to logs.
        log.info("%s - %s", self.address_string(), fmt % args)


def make_server(host: str = "0.0.0.0", port: int = 8080) -> ThreadingHTTPServer:
    prefix = normalize_prefix(os.environ.get("FACTORY_APP_PATH"))
    data_dir = os.environ.get("FA_DATA_DIR") or DEFAULT_DB
    os.makedirs(data_dir, exist_ok=True)
    storage = Storage(os.path.join(data_dir, "feature-atlas.db"))
    FeatureAtlasHandler.prefix = prefix
    FeatureAtlasHandler.storage = storage
    FeatureAtlasHandler.jira_client = jira.JiraClient()
    server = ThreadingHTTPServer((host, port), FeatureAtlasHandler)
    server.storage = storage  # exposed for tests/gates
    return server


def main():
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    server = make_server()
    log.info("Feature Atlas listening on 0.0.0.0:%s prefix=%r",
             server.server_address[1], FeatureAtlasHandler.prefix)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.storage.close()


if __name__ == "__main__":
    main()
