"""Feature Atlas HTTP server (Python standard library only).

Listens on 0.0.0.0:8080. All routes (pages, static assets, API) are served
under the configurable application prefix from the FACTORY_APP_PATH
environment variable (e.g. "/portal"), always with leading/trailing slash
normalized to "/...".
"""

from __future__ import annotations

import socket

if __name__ == "__main__":
    # Queue early proxy connections while imports and SQLite startup finish.
    listener = socket.create_server(("0.0.0.0", 8080))

import datetime
import hmac
import json
import logging
import os
import re
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from app import attention, delivery, github, jira, pr as prmod, progress, release, scope
from app.settings import IntegrationSettings
from app.storage import Storage

log = logging.getLogger("feature-atlas")

STATIC_DIR = Path(__file__).resolve().parent / "static"

DEFAULT_DB = os.environ.get("FA_DATA_DIR", "/var/lib/feature-atlas")

# Refresh policy (configurable; see docs/operations notes in README).
DEFAULT_CADENCE_SECONDS = 25 * 60       # periodic refresh cadence (~25 min)
DEFAULT_FRESH_WINDOW_SECONDS = 60 * 60  # freshness window (1 h), independent

JIRA_SOURCE = "jira"
GITHUB_SOURCE = "github"


def _clock() -> str:
    """Current UTC time as ISO string; tests monkeypatch this for a
    controlled clock."""
    return datetime.datetime.now(datetime.UTC).isoformat()


def _parse_iso(ts: str | None) -> datetime.datetime | None:
    if not ts:
        return None
    try:
        return datetime.datetime.fromisoformat(ts)
    except ValueError:
        return None


def cadence_seconds() -> float:
    try:
        return float(os.environ.get("FA_REFRESH_CADENCE", DEFAULT_CADENCE_SECONDS))
    except ValueError:
        return float(DEFAULT_CADENCE_SECONDS)


def refresh_intervals(storage: Storage) -> dict:
    schedule = storage.refresh_schedule()
    if schedule:
        return {source: minutes * 60 for source, minutes in schedule.items()}
    return dict.fromkeys((JIRA_SOURCE, GITHUB_SOURCE), max(.1, cadence_seconds()))


def fresh_window_seconds() -> float:
    try:
        return float(os.environ.get("FA_FRESH_WINDOW", DEFAULT_FRESH_WINDOW_SECONDS))
    except ValueError:
        return float(DEFAULT_FRESH_WINDOW_SECONDS)


def is_stale(last_ok_at: str | None) -> bool:
    """True when a source has never been verified or is older than the
    configured freshness window."""
    ts = _parse_iso(last_ok_at)
    if ts is None:
        return True
    now = _parse_iso(_clock())
    if now is None:
        return True
    return (now - ts).total_seconds() > fresh_window_seconds()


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


def build_project_data(release_row: dict | None, items: list[dict],
                       map_data: dict | None = None, counts: dict | None = None,
                       pr_counts: dict | None = None,
                       progress_data: dict | None = None,
                       sync_states: dict | None = None,
                       delivery_data: dict | None = None,
                       attention_data: dict | None = None) -> dict:
    if release_row is None:
        return {"release": None, "header": None, "items": [],
                "map": None, "counts": None, "pr_counts": None,
                "progress": None,
                "delivery": None, "attention": None,
                "sync": {"state": "idle"}}
    header = release.project_header(release_row, today=today_str())
    if sync_states is not None:
        sync_block = sync_states
    else:
        # Backward-compatible fallback: derive a single state from items.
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
        sync_block = {"global": state,
                      "synced_at": next((i["synced_at"] for i in items if i.get("synced_at")), None)}
    return {
        "release": release_row,
        "header": header,
        "items": items,
        "map": map_data,
        "counts": counts,
        "pr_counts": pr_counts,
        "progress": progress_data,
        "delivery": delivery_data,
        "attention": attention_data,
        "sync": sync_block,
    }


def scope_keys(release_row: dict, manual: list[dict]) -> list[str]:
    keys = [r["key"] for r in release_row["references"]]
    for m in manual:
        if m["key"] not in keys:
            keys.append(m["key"])
    return keys


def now_iso() -> str:
    return _clock()


def _collect_scope_issues(discovery: dict) -> list[str]:
    """All issue keys in the discovery (scope + related), for PR discovery."""
    return list(discovery["issues"].keys())


def discover_prs(storage: Storage, gh_client: github.GithubClient | None,
                 discovery: dict, keys: list[str], report=None, *, paused=None) -> tuple[dict, dict, dict] | None:
    """Discover PRs for the scope using Jira dev links + text search.

    Returns ``(prs, associations, coverage)``:

    * ``prs``: ``{"repo#number": pr_dict}`` enriched with review/CI/conflict.
    * ``associations``: ``{key: [{"repo","number","provenance"}]}``.
    * ``coverage``: ``{key: {"complete": bool}}`` — False when any query for
      the scope was limited/failed, so absence is never presented as
      confirmed.

    A missing or failed GitHub client yields no PRs but marks every key
    ``unverifiable`` (coverage False) when the client exists, or leaves
    coverage empty (never queried) when it does not.
    """
    if gh_client is None or not gh_client.api_url:
        return {}, {}, {}
    # Collect dev links from discovered issues.
    dev_links: dict[str, list[dict]] = {}
    for key, issue in discovery["issues"].items():
        for ln in issue.get("dev_links") or []:
            dev_links.setdefault(key, []).append(ln)
    # Search for PRs referencing each scope key.
    prs: dict[str, dict] = {}
    complete_all = True
    for index, key in enumerate(keys, 1):
        if paused and paused():
            return None
        if report:
            report("github", current=index, total=len(keys))
        try:
            found, complete = gh_client.search_prs(key)
        except github.GithubError:
            found, complete = [], False
        if not complete:
            complete_all = False
        for p in found:
            prs[f"{p['repo']}#{p['number']}"] = p
    # Also fetch PRs referenced by dev links (they may not match text search).
    for key, links in dev_links.items():
        for ln in links:
            ident = f"{ln['repo']}#{ln['number']}"
            if ident not in prs:
                if paused and paused():
                    return None
                try:
                    p = gh_client.fetch_pr(ln["repo"], ln["number"])
                except github.GithubError:
                    p = None
                if p:
                    prs[ident] = p
                else:
                    complete_all = False
    # Enrich each PR with review/CI/conflict (bounded, per-PR).
    enriched: dict[str, dict] = {}
    for index, (ident, p) in enumerate(prs.items(), 1):
        if paused and paused():
            return None
        if report:
            report("github", current=index, total=len(prs), detail="reviews")
        try:
            full = gh_client.full(p["repo"], p["number"])
        except github.GithubError:
            full = dict(p)
            full["checks"] = None
            full["review"] = None
            full["conflict"] = github._conflict(p.get("mergeable"),
                                                p.get("mergeable_state"))
        if not full or full.get("checks") is None or full.get("review") is None:
            complete_all = False
        enriched[ident] = full or dict(p)
    # One logical association per (key, repo, number); multiple evidences
    # (dev link + text) merge without losing provenance.
    associations = prmod.build_associations(list(enriched.values()),
                                            dev_links, keys)
    coverage = {k: {"complete": complete_all} for k in keys}
    return enriched, associations, coverage


def _release_tag(release_row: dict) -> str:
    """The release tag compared against PR base branches and Jira targets.

    The configured release is a free-form name (e.g. ``"OCP 4.19"``); the
    correspondence evidence is keyed by the version tag (``"4.19"``). The
    tag is the last whitespace-separated token when it looks like a
    version, otherwise the whole name.
    """
    name = (release_row.get("name") or "").strip()
    tokens = name.split()
    if tokens and tokens[-1].replace(".", "").isdigit():
        return tokens[-1]
    return scope.release_version(name)


def _correspondence() -> dict:
    """Release-branch correspondence evidence, configurable.

    Decisions §5.4 / D-06: the correspondence between the configured
    release and the valid destination branches is a domain fact that must
    be established per repository before a destination can be classified.
    It is supplied by the ``FA_BRANCH_CORRESPONDENCE`` environment variable
    (JSON: ``{"repo": {"release": "base_ref"}}``) and is provisional until
    the domain review approves it. When absent, no destination is
    established and delivery falls back to ``unverifiable`` where needed.
    """
    raw = os.environ.get("FA_BRANCH_CORRESPONDENCE")
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except ValueError:
        return {}
    return data if isinstance(data, dict) else {}


def _assemble_project(rel: dict, storage: Storage, release_id: int) -> dict:
    """Build the full project payload from the persisted last-valid state.

    Shared by the refresh path and the serve path: the Jira graph and the PR
    snapshot are each read from storage as of their own last successful
    source query, and the progress, delivery and attention blocks are
    computed from them.
    """
    manual = storage.manual_refs(release_id)
    graph = storage.load_graph(release_id)
    # Old snapshots used Jira's REST self link, not its browser URL.
    for key, issue in graph["issues"].items():
        url = issue.get("url") or ""
        if "/rest/api/" in url:
            issue["url"] = url.split("/rest/api/")[0] + "/browse/" + key
    sc = scope.compute_scope(
        graph,
        roots=[r["key"] for r in rel["references"]],
        manual=[m["key"] for m in manual])
    map_data = scope.build_map(graph, sc, rel["name"])
    counts = scope.scope_counts(map_data)
    prog = progress.compute_progress(graph, sc)
    prs_payload = storage.load_prs(release_id)
    if prs_payload is None:
        prs, associations, coverage = {}, {}, {}
    else:
        prs = prs_payload.get("prs", {})
        associations = prs_payload.get("associations", {})
        coverage = prs_payload.get("coverage", {})
    if rel["pr_paused"] or any((storage.source_state(release_id, src) or {}).get("error")
                               for src in (JIRA_SOURCE, GITHUB_SOURCE)):
        coverage = {key: {"complete": False} for key in sc}
    map_data = prmod.attach_prs(map_data, prs, associations, coverage)
    pr_counts = prmod.pr_counts(map_data)
    progress.annotate_branches(map_data, graph)
    delivery_data = delivery.compute_delivery(
        graph, associations, prs, coverage,
        _release_tag(rel), _correspondence(), sc)
    attention_data = {name: fn(map_data) for name, fn in attention.FILTERS.items()}
    return build_project_data(rel, storage.sync_items(release_id),
                              map_data, counts, pr_counts, prog,
                              sync_states=source_states_view(storage,
                                                             release_id),
                              delivery_data=delivery_data,
                              attention_data=attention_data)


def run_refresh(storage: Storage, jira_client: jira.JiraClient | None,
                release_id: int,
                gh_client: github.GithubClient | None = None, *, report=None,
                sources=None) -> dict:
    """Refresh one project: Jira and GitHub are queried independently.

    Each source keeps its own persisted state (last successful query, error,
    coverage). A failure of one source never blocks or invalidates the other:

    * Jira success -> new graph, sync items and Jira timestamp.
    * Jira failure -> previous graph/sync items are preserved; Jira records
      the error and keeps its previous timestamp.
    * GitHub success -> new PR snapshot (prs, associations, coverage) and
      timestamp.
    * GitHub failure (or Jira failure, which leaves no discovery to search)
      -> the previous PR snapshot is preserved with its original timestamp.

    Returns the project data ready to serve, built from the persisted
    (last valid per source) state.
    """
    if sources is None or JIRA_SOURCE in sources:
        _refresh_jira(storage, jira_client, release_id, report)
    if storage.pr_paused(release_id):
        if report:
            report("github", "paused")
    elif sources is None or GITHUB_SOURCE in sources:
        _refresh_github(storage, gh_client, release_id, report)
    if report:
        report("map")
    return _serve_project(storage, release_id)


def _refresh_jira(storage, jira_client, release_id, report):
    rel = storage.get_release(release_id)
    manual = storage.manual_refs(release_id)
    keys = scope_keys(rel, manual)

    # --- Jira (independent) -------------------------------------------
    check_access = False

    def fetch_issue(key):
        nonlocal check_access
        if report:
            report("jira", key=key)
        try:
            return jira_client.fetch_full(key)
        except jira.JiraError as exc:
            if exc.status in (401, 404):
                check_access = True
            raise

    discovery = scope.discover(fetch_issue,
                               jira_client.list_children, keys,
                               manual=[m["key"] for m in manual])
    items = list(discovery["issues"].values())
    verified = [i for i in items if not i.get("error")]
    previous = storage.load_graph(release_id)
    for issue in verified:
        old = (previous or {}).get("issues", {}).get(issue["key"], {})
        if ((old.get("links") and not issue["links_read"]) or
                (old.get("dev_links") and not issue["dev_read"])):
            discovery["complete"] = False
    if not discovery["complete"]:
        if verified:
            storage.save_graph(release_id, scope.merge_partial(previous, discovery)
                               if previous else discovery)
            storage.save_sync_items(release_id, verified)
        reason = next((i["error"] for i in items if i.get("error")),
                      "Incomplete Jira results")
        if check_access:
            if report:
                report("jira", detail="account")
            reason = jira_client.access_error() or reason
        storage.save_source_state(release_id, JIRA_SOURCE, error=reason, complete=False)
        log.warning("Jira refresh failed for release %s: %s",
                    release_id, reason)
    else:
        storage.save_sync_items(release_id, [
            {"key": i["key"], "title": i.get("title"),
             "status": i.get("status"), "url": i.get("url"),
             "error": i.get("error")} for i in items])
        storage.save_graph(release_id, discovery)
        storage.save_source_state(release_id, JIRA_SOURCE,
                                  last_ok_at=now_iso(), error=None,
                                  complete=True)

    if report:
        report("jira", "done" if discovery["complete"] else "partial", count=len(verified))


def _refresh_github(storage, gh_client, release_id, report):
    graph = storage.load_graph(release_id)
    if graph and gh_client is not None and gh_client.api_url:
        result = discover_prs(storage, gh_client, graph, list(graph["issues"]), report,
                              paused=lambda: storage.pr_paused(release_id))
        if result is None or storage.pr_paused(release_id):
            if report:
                report("github", "paused")
            return
        prs, associations, coverage = result
        # discover_prs records per-key coverage instead of raising. The
        # source is treated as failed when no key could be verified (e.g.
        # GitHub unreachable / rate limited), in which case the previous PR
        # snapshot is preserved with its original timestamp.
        any_complete = any(c.get("complete") for c in coverage.values())
        if not any_complete and coverage:
            if prs:
                cached = storage.load_prs(release_id) or {}
                for ident, old in cached.get("prs", {}).items():
                    if ident not in prs or not prs[ident].get("head_sha"):
                        prs[ident] = old
                for key, links in cached.get("associations", {}).items():
                    current = associations.setdefault(key, [])
                    known = {(a["repo"], a["number"]): a for a in current}
                    for link in links:
                        match = known.get((link["repo"], link["number"]))
                        if match:
                            match["provenance"] = sorted(set(match["provenance"] + link["provenance"]))
                        else:
                            current.append(link)
                storage.save_prs(release_id, {"prs": prs, "associations": associations,
                                              "coverage": coverage})
            storage.save_source_state(release_id, GITHUB_SOURCE,
                                      error="GitHub results could not be verified", complete=False)
            log.warning("GitHub refresh failed for release %s", release_id)
        else:
            storage.save_prs(release_id, {
                "prs": prs, "associations": associations,
                "coverage": coverage})
            storage.save_source_state(release_id, GITHUB_SOURCE,
                                      last_ok_at=now_iso(), error=None,
                                      complete=True)
        if report:
            report("github", "partial" if coverage and not any_complete else "done",
                   count=len(prs))
    elif report:
        report("github", "blocked" if gh_client and gh_client.api_url else "disabled")


def _configured_sources() -> list[str]:
    """Sources that are actually configured (Jira always relevant; GitHub
    only when an API URL is set). An unconfigured source is not relevant and
    must not block a satisfactory global state."""
    sources = [JIRA_SOURCE]
    _, gh = FeatureAtlasHandler.integration_clients()
    if gh is not None and gh.api_url:
        sources.append(GITHUB_SOURCE)
    return sources


def source_states_view(storage: Storage, release_id: int) -> dict:
    """Per-source freshness view for the project payload.

    Each source reports: last successful query (or None), current error
    (or None), and a state among ``ok`` (fresh), ``stale`` (verified but
    older than the freshness window), ``error`` (last attempt failed and is
    fresh enough to be shown), and ``never`` (no successful query yet).
    The global state is only ``ok`` when every configured source is fresh;
    otherwise it is ``partial``/``stale``/``error``/``syncing``.
    """
    out: dict = {}
    for source in (JIRA_SOURCE, GITHUB_SOURCE):
        st = storage.source_state(release_id, source)
        if st is None or st["last_ok_at"] is None:
            state = "never"
        elif st["error"] and is_stale(st["last_ok_at"]) is False:
            # A fresh failure: show the error, data is as of last ok.
            state = "error"
        elif is_stale(st["last_ok_at"]):
            state = "stale"
        else:
            state = "ok"
        out[source] = {
            "last_ok_at": st["last_ok_at"] if st else None,
            "error": st["error"] if st else None,
            "state": state,
        }
    configured = _configured_sources()
    out[GITHUB_SOURCE]["configured"] = GITHUB_SOURCE in configured
    if storage.pr_paused(release_id):
        out[GITHUB_SOURCE].update(state="paused", error=None)
        configured = [JIRA_SOURCE]
    relevant = [out[s] for s in configured]
    states = {v["state"] for v in relevant}
    has_error = any(v["error"] for v in relevant)
    # Global state: only "ok" when every source is fresh (spec §4.14). A
    # source never verified means the first run is pending or failed without
    # data ("error" when a failure is recorded, "syncing" when pending). A
    # fresh failure on one source while the other has data is "partial".
    # Stale data is "stale".
    if states == {"ok"}:
        state = "ok"
    elif "never" in states:
        state = "error" if has_error else "syncing"
    elif "error" in states:
        state = "partial"
    elif "stale" in states:
        state = "stale"
    else:
        state = "ok"
    out["state"] = state
    out["sources"] = {"jira": out.pop("jira"), "github": out.pop("github")}
    return out


class RefreshCoordinator:
    """Per-project refresh coordination: no duplicate concurrent runs.

    ``request_refresh`` runs the refresh inline when the project is free and
    returns the fresh payload. When a run is already in flight it records a
    pending flag (so references added meanwhile are picked up by the next
    run) and returns ``None`` without starting a second run.
    """

    def __init__(self, storage: Storage, clients=None):
        self.storage = storage
        self.clients = clients
        self._locks: dict[int, threading.Lock] = {}
        self._lock_guard = threading.Lock()
        self._pending: dict[int, bool] = {}
        self._activity: dict[int, dict] = {}
        self._started = time.monotonic()
        self._finished = {}

    def activity(self, release_id: int) -> dict:
        # Step values are replaced, never mutated after publication.
        with self._lock_guard:
            return self._activity.get(release_id, {}).copy()

    def due_sources(self, release_id, *, periodic=False):
        intervals = refresh_intervals(self.storage)
        now = time.monotonic()
        due = set()
        for source in _configured_sources():
            if source == GITHUB_SOURCE and self.storage.pr_paused(release_id):
                continue
            with self._lock_guard:
                finished = self._finished.get((release_id, source))
            if periodic:
                if now - (finished if finished is not None else self._started) >= intervals[source]:
                    due.add(source)
            else:
                state = self.storage.source_state(release_id, source)
                if is_stale(state and state["last_ok_at"]):
                    due.add(source)
        return due

    def _run(self, release_id, jira_client, gh_client, sources=None):
        jira_state = "running" if sources is None or JIRA_SOURCE in sources else "skipped"
        gh_state = "pending" if gh_client and gh_client.api_url else "disabled"
        if self.storage.pr_paused(release_id):
            gh_state = "paused"
        elif gh_state == "pending" and sources is not None and GITHUB_SOURCE not in sources:
            gh_state = "skipped"
        with self._lock_guard:
            self._activity[release_id] = {
                "jira": {"state": jira_state},
                "github": {"state": gh_state},
                "map": {"state": "pending"},
            }

        def report(step, state="running", **fields):
            with self._lock_guard:
                self._activity[release_id][step] = {"state": state, **fields}
                if step != "map" and state in ("done", "partial", "blocked"):
                    self._finished[release_id, step] = time.monotonic()

        try:
            data = run_refresh(self.storage, jira_client, release_id, gh_client, report=report,
                               sources=sources)
        except Exception:
            with self._lock_guard:
                steps = self._activity[release_id]
                for step, value in steps.items():
                    if value["state"] in ("running", "pending"):
                        steps[step] = {"state": "failed" if value["state"] == "running" else "blocked"}
            raise
        report("map", "done" if data.get("map") else "blocked")
        return data

    def _lock_for(self, release_id: int) -> threading.Lock:
        with self._lock_guard:
            lock = self._locks.get(release_id)
            if lock is None:
                lock = threading.Lock()
                self._locks[release_id] = lock
            return lock

    def request_refresh(self, release_id: int, jira_client=None, gh_client=None,
                        force: bool = False, *, sources=None):
        """Return the fresh project payload, or None when a run is in flight.

        With ``force`` (manual refresh) the request still coalesces: it never
        starts a second run while one is active; the pending flag guarantees
        the in-flight run's successor picks up any late additions.
        """
        lock = self._lock_for(release_id)
        if not lock.acquire(blocking=False):
            if sources is None:
                self.mark_pending(release_id)
            return None
        try:
            use_settings = self.clients is not None and jira_client is None and gh_client is None
            if use_settings:
                jira_client, gh_client = self.clients()
            data = self._run(release_id, jira_client, gh_client, sources)
            # A trigger that arrived while this run was in flight (e.g. a
            # reference added or a manual refresh requested) is honoured with
            # exactly one follow-up pass, so the addition is processed in
            # this execution without waiting the next cadence.
            if self._take_pending(release_id):
                if use_settings:
                    jira_client, gh_client = self.clients()
                data = self._run(release_id, jira_client, gh_client)
            return data
        finally:
            lock.release()

    def _take_pending(self, release_id: int) -> bool:
        with self._lock_guard:
            pending = bool(self._pending.get(release_id))
            if pending:
                self._pending.pop(release_id, None)
            return pending

    def _had_pending(self, release_id: int) -> bool:
        with self._lock_guard:
            return bool(self._pending.get(release_id))

    def mark_pending(self, release_id: int):
        """Flag a late addition so the next scheduled run picks it up."""
        with self._lock_guard:
            self._pending[release_id] = True

    def due_releases(self) -> list[dict]:
        """Releases that need a refresh: never verified, or outside the
        freshness window, or pending a late addition."""
        due = []
        for rel in self.storage.all_releases():
            rid = rel["id"]
            if self._had_pending(rid) or self.due_sources(rid):
                due.append(rel)
        return due


def _serve_project(storage: Storage, release_id: int) -> dict:
    """Build the project payload from persisted last-valid per-source state.

    No live source queries: the Jira graph and the PR snapshot are each read
    from storage as of their own last successful source query.
    """
    rel = storage.get_release(release_id)
    if rel is None:
        return build_project_data(None, [])
    graph = storage.load_graph(release_id)
    if graph is None:
        return build_project_data(rel, storage.sync_items(release_id),
                                  None, None,
                                  sync_states=source_states_view(storage,
                                                                 release_id))
    return _assemble_project(rel, storage, release_id)


PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Feature Atlas</title>
<link rel="stylesheet" href="{prefix}/static/app.css">
</head>
<body>
<header class="app-header">
  <a class="brand" href="{prefix}/">Feature Atlas</a>
  <div class="header-actions">
    <a id="all-releases" class="btn" href="{prefix}/" hidden>All releases</a>
    <a class="btn" href="{prefix}/admin/settings">Settings</a>
    <button id="new-project" type="button" class="btn">New release</button>
  </div>
</header>
<main>
  <section id="release-picker" hidden aria-labelledby="releases-title">
    <h1 id="releases-title">Releases</h1>
    <p>Choose a release to explore its work map.</p>
    <div id="release-list"></div>
  </section>
  <p id="load-status" role="status">Loading releases…</p>
  <section id="project-form" hidden>
    <h1 id="project-form-title">New release</h1>
    <form id="release-form" action="{prefix}/api/releases" method="post" novalidate>
      <div class="field">
        <label for="f-name">Release name or version</label>
        <input id="f-name" name="name" type="text" autocomplete="off">
        <p class="error" data-error-for="name" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-branch-cut">Branch Cut (deadline)</label>
        <input id="f-branch-cut" name="branch_cut" type="date">
        <p class="error" data-error-for="branch_cut" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-feature-freeze">Feature Freeze (optional)</label>
        <input id="f-feature-freeze" name="feature_freeze" type="date">
        <p class="error" data-error-for="feature_freeze" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-code-freeze">Code Freeze (optional)</label>
        <input id="f-code-freeze" name="code_freeze" type="date">
        <p class="error" data-error-for="code_freeze" role="alert" hidden></p>
      </div>
      <div class="field">
        <label for="f-references">OCPSTRAT references (one Jira key or URL per line)</label>
        <textarea id="f-references" name="references" rows="4"
                  placeholder="OCPSTRAT-4135&#10;https://jira.svc.redhat.com/browse/OCPSTRAT-9"></textarea>
        <p class="error" data-error-for="references" role="alert" hidden></p>
      </div>
      <label class="pause-option"><input type="checkbox" name="pause_prs" value="1"> Start with PR updates paused</label>
      <button type="submit" class="btn primary">Create release</button>
      <a class="btn" href="{prefix}/">Cancel</a>
    </form>
  </section>
  <section id="project-view" hidden>
    <nav class="sections" aria-label="Release sections">
      <div class="nav-caption"><span>Sections</span><span>Progress</span></div>
      <div id="section-links"></div>
      <select id="section-picker" aria-label="Go to initiative"></select>
    </nav>
    <div class="workspace">
    <header id="project-header" class="project-header">
      <h1 id="release-name"></h1>
      <dl class="milestones">
        <div><dt>Branch Cut</dt><dd id="m-branch-cut"></dd></div>
        <div><dt>Countdown</dt><dd id="m-days"></dd></div>
        <div><dt>Next milestone</dt><dd id="m-next"></dd></div>
      </dl>
      <details class="calendar">
        <summary>Calendar · <span id="m-source">manual</span></summary>
        <div id="milestone-list"></div>
      </details>
    </header>
    <section aria-labelledby="sync-title">
      <div class="map-heading">
        <h2 id="sync-title">Work map</h2>
        <div class="sync-actions">
          <button id="manual-refresh" type="button" class="btn primary" hidden>Refresh</button>
          <button id="retry-sync" type="button" class="btn primary" hidden>Retry</button>
        </div>
      </div>
      <div id="sync-panel">
        <p id="sync-state" role="status"></p>
        <div id="source-freshness"></div>
        <details id="activity" hidden>
          <summary><span id="activity-label" role="status"></span></summary>
          <ol id="activity-steps"></ol>
        </details>
      </div>
      <div id="overview">
      <div class="overview">
      <section id="progress" aria-labelledby="progress-title" hidden>
        <h3 id="progress-title">Jira progress</h3>
        <p id="progress-global" role="status"></p>
        <progress id="progress-bar" aria-labelledby="progress-global" hidden></progress>
        <ul id="progress-by-type" class="progress-list"></ul>
        <p id="progress-own"></p>
        <details id="progress-review" hidden>
          <summary></summary>
          <ul></ul>
        </details>
        <p id="progress-explanation"></p>
      </section>
      <section id="attention" aria-labelledby="attention-title" hidden>
        <h3 id="attention-title">Needs attention</h3>
        <div id="attention-filters"></div>
      </section>
      </div>
      <p id="scope-counts"></p>
      </div>
      <div id="branch-actions" hidden>
        <a href="#map">← Back to map</a>
        <button type="button" class="btn" id="expand-all">Expand all</button>
        <button type="button" class="btn" id="collapse-all">Collapse all</button>
      </div>
      <ul id="initiatives" class="initiatives"></ul>
    </section>
    <section id="expand-scope" aria-labelledby="expand-title">
      <h2 id="expand-title">Extend scope</h2>
      <form id="add-ref-form" novalidate>
        <div class="field">
          <label for="f-ref">Reference (Jira key or URL)</label>
          <input id="f-ref" name="reference" type="text" autocomplete="off"
                 placeholder="OCPSTRAT-9, CNTRLPLANE-5197, OCPBUGS-123…">
          <p class="error" data-error-for="reference" role="alert" hidden></p>
        </div>
        <div class="field">
          <label for="f-ref-kind">Reference type</label>
          <select id="f-ref-kind" name="kind">
            <option value="initiative">Another initiative (OCPSTRAT)</option>
            <option value="epic">Epic</option>
            <option value="bug">Bug</option>
            <option value="related" selected>Include a related issue</option>
          </select>
        </div>
        <button type="submit" class="btn primary">Add to release</button>
      </form>
    </section>
    </div>
  </section>
  <section id="empty-state" hidden>
    <p>Create a release from your OCPSTRAT list to explore its epics, tasks and pull requests.</p>
    <button id="empty-new" type="button" class="btn primary">Create a release</button>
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
    gh_client: github.GithubClient | None = None
    settings: IntegrationSettings | None = None
    coordinator: RefreshCoordinator | None = None
    sync_lock = threading.Lock()  # legacy, kept for compatibility

    @classmethod
    def integration_clients(cls):
        if cls.settings is None:
            return cls.jira_client, cls.gh_client
        return cls.settings.clients(cls.jira_client, cls.gh_client)

    # --- routing -------------------------------------------------------
    def do_GET(self):
        path = self._rel_path()
        if path is None:
            self._not_found()
            return
        full = urllib.parse.urlsplit(self.path).path
        if path == "/api/status":
            self._status()
        elif path == "/api/activity":
            rel = self._selected_release()
            if rel is not None:
                self._json(200, self.coordinator.activity(rel["id"]) if rel else {})
        elif path == "/api/releases":
            self._releases()
        elif path == "/api/projects":
            self._projects()
        elif path == "/admin/settings":
            self._settings_page()
        elif full.startswith(self.prefix + "/static/"):
            self._static()
        elif path == "/":
            self._page()
        else:
            self._not_found()

    def do_POST(self):
        path = self._rel_path()
        if path == "/admin/settings":
            self._settings_page(save=True)
            return
        if path == "/api/releases":
            self._create_release()
            return
        if path == "/api/retry":
            self._retry()
            return
        if path == "/api/add-reference":
            self._add_reference()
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

    def _send(self, code: int, body: bytes, content_type: str, headers=()):
        self.send_response(code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        for name, value in headers:
            self.send_header(name, value)
        self.end_headers()
        self.wfile.write(body)

    def _json(self, code: int, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self._send(code, body, "application/json; charset=utf-8")

    def _not_found(self):
        self._json(404, {"error": "not found"})

    def _page(self):
        html = PAGE.format(prefix=self.prefix, json_prefix=json.dumps(self.prefix))
        self._send(200, html.encode("utf-8"), "text/html; charset=utf-8")

    def _settings_page(self, save=False):
        headers = (
            ("Cache-Control", "no-store"),
            ("Referrer-Policy", "no-referrer"),
            ("Content-Security-Policy",
             "default-src 'none'; style-src 'self'; form-action 'self'; frame-ancestors 'none'; base-uri 'none'"),
        )
        mime = "text/plain; charset=utf-8"
        credentials = self.settings.credentials() if self.settings is not None else None
        if credentials is None:
            self._send(503, "Settings are disabled. Ask the operator to enable administrator access.".encode(), mime, headers)
            return
        expected, csrf = credentials
        scheme, _, supplied = self.headers.get("Authorization", "").partition(" ")
        if scheme.lower() != "basic" or not hmac.compare_digest(supplied.encode(), expected):
            challenge = ("WWW-Authenticate", 'Basic realm="Feature Atlas admin", charset="UTF-8"')
            self._send(401, b"Authorization required", mime, (*headers, challenge))
            return
        error = ""
        status = 200
        if save:
            length = self.headers.get("Content-Length", "")
            if (self.headers.get_content_type() != "application/x-www-form-urlencoded"
                    or not length.isascii() or not length.isdecimal()
                    or len(length) > 5 or not 0 < int(length) <= 16384):
                self._send(400, "Invalid settings form.".encode(), mime, headers)
                return
            try:
                form = self._read_form()
                if not hmac.compare_digest(form.get("csrf", "").encode(), csrf.encode()):
                    self._send(403, b"Invalid settings confirmation", mime, headers)
                    return
                if form.get("source") in ("schedule", "pr_updates"):
                    self.settings.save_refresh(self.storage, form)
                    if hasattr(self.server, "scheduler"):
                        self.server.scheduler.wake.set()
                else:
                    self.settings.save(form.get("source", ""), form, (self.jira_client, self.gh_client))
            except UnicodeError:
                status, error = 400, "Invalid settings form."
            except ValueError as exc:
                status, error = 400, str(exc)
            except OSError:
                status, error = 500, "Could not save settings to the data volume."
            else:
                location = ("Location", self.prefix + "/admin/settings?saved=1")
                self._send(303, b"", mime, (*headers, location))
                return
        saved = urllib.parse.urlsplit(self.path).query == "saved=1"
        body = self.settings.render(self.prefix, csrf, self.integration_clients(),
                                    intervals=refresh_intervals(self.storage),
                                    releases=self.storage.all_releases(), saved=saved, error=error)
        self._send(status, body, "text/html; charset=utf-8", headers)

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
        jira_client, gh_client = self.integration_clients()
        self._json(200, {
            "status": "ok",
            "version": "0.1.0",
            "app_path": self.prefix,
            "releases": len(self.storage.all_releases()),
            "jira_configured": bool(jira_client and jira_client.base_url),
            "github_configured": bool(gh_client and gh_client.api_url),
            "time": datetime.datetime.now(datetime.UTC).isoformat(),
        })

    def _releases(self):
        # Summarize saved Jira data only. Listing releases never starts discovery.
        rows = []
        for rel in reversed(self.storage.all_releases()):
            rid = rel["id"]
            graph = self.storage.load_graph(rid)
            manual = self.storage.manual_refs(rid)
            indicator = None
            if graph:
                included = scope.compute_scope(graph, roots=[r["key"] for r in rel["references"]],
                                               manual=[m["key"] for m in manual])
                indicator = progress.compute_progress(graph, included)["global"]
            rows.append({"id": rid, "header": release.project_header(rel, today_str()),
                         "roots": len(scope_keys(rel, manual)), "progress": indicator,
                         "sync": source_states_view(self.storage, rid)})
        self._json(200, {"releases": rows})

    def _query(self):
        return urllib.parse.parse_qs(urllib.parse.urlsplit(self.path).query, keep_blank_values=True)

    def _selected_release(self):
        ids = self._query().get("release")
        if ids is None:
            # Legacy single-release clients omit the ID. Never retarget a
            # write to another release when the intended project is ambiguous.
            if self.command == "POST":
                releases = self.storage.all_releases()
                if len(releases) != 1:
                    self._json(400 if releases else 404, {"error": "Select a release."})
                    return None
                return releases[0]
            return self.storage.latest_release() or {}
        if len(ids) != 1 or not re.fullmatch(r"[1-9][0-9]{0,17}", ids[0]):
            self._json(400, {"error": "Invalid release ID."})
            return None
        rel = self.storage.get_release(int(ids[0]))
        if not rel:
            self._json(404, {"error": "Release not found."})
        return rel

    def _projects(self):
        rel = self._selected_release()
        if rel is None:
            return
        if not rel:
            self._json(200, build_project_data(None, []))
            return
        # Serve the last valid state persisted by the last refresh run
        # (never a live query): Jira graph + PR snapshot, each as of its own
        # last successful source query.
        data = _serve_project(self.storage, rel["id"])
        # Opening a project that has no data yet, or whose data is stale,
        # starts a background refresh (coalesced; never duplicate).
        if "cached" not in self._query() and self.coordinator:
            sources = self.coordinator.due_sources(rel["id"])
            if sources:
                threading.Thread(target=self.coordinator.request_refresh, args=(rel["id"],),
                                 kwargs={"sources": sources}, daemon=True).start()
        self._json(200, data)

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
        release_id = self.storage.create_release(out["value"], pause_prs=form.get("pause_prs") == "1")
        if self._query().get("background") == ["1"]:
            data = _serve_project(self.storage, release_id)
            threading.Thread(target=self.coordinator.request_refresh, args=(release_id,), daemon=True).start()
            self._json(201, data)
            return
        data = self.coordinator.request_refresh(release_id, force=True)
        if data is None:
            data = _serve_project(self.storage, release_id)
        self._json(201, data)

    def _retry(self):
        rel = self._selected_release()
        if rel is None:
            return
        data = self.coordinator.request_refresh(rel["id"], force=True)
        if data is None:
            # A run is already in flight; serve the last valid state.
            data = _serve_project(self.storage, rel["id"])
        self._json(200, data)

    def _add_reference(self):
        form = self._read_form()
        raw = (form.get("reference") or "").strip()
        kind = (form.get("kind") or "related").strip()
        if kind not in ("initiative", "epic", "bug", "related"):
            kind = "related"
        key, err = release.normalize_reference(raw)
        if key is None:
            self._json(400, {"errors": [{"field": "reference", "message": err}]})
            return
        rel = self._selected_release()
        if rel is None:
            return
        # explicit membership decision, independent of the discovery
        self.storage.add_manual_ref(rel["id"], key, kind)
        data = self.coordinator.request_refresh(rel["id"])
        if data is None:
            # A run is in flight: the addition is recorded (manual ref
            # persisted) and will be picked up by the follow-up pass of the
            # current execution or the next scheduled one. Serve the last
            # valid state meanwhile.
            self.coordinator.mark_pending(rel["id"])
            data = _serve_project(self.storage, rel["id"])
        self._json(201, data)

    def log_message(self, fmt, *args):
        # No request data that could carry credentials goes to logs.
        if getattr(self, "path", "").partition("?")[0] == self.prefix + "/admin/settings":
            log.info("%s - integration settings request", self.address_string())
            return
        log.info("%s - %s", self.address_string(), fmt % args)


class _Scheduler:
    """Check independent source deadlines and wake immediately on settings changes."""

    def __init__(self, coordinator: RefreshCoordinator,
                 interval: float | None = None,
                 start_delay: float = 0.2):
        self.coordinator = coordinator
        self.interval = interval
        self.start_delay = start_delay
        self._stop = threading.Event()
        self.wake = threading.Event()
        self._thread: threading.Thread | None = None

    def start(self):
        self._thread = threading.Thread(target=self._run, daemon=True)
        self._thread.start()

    def _run(self):
        if self._stop.wait(self.start_delay):
            return
        self._pass()
        while not self._stop.is_set():
            intervals = refresh_intervals(self.coordinator.storage)
            self.wake.wait(self.interval or min(15, *intervals.values()))
            self.wake.clear()
            self._pass(periodic=True)

    def _pass(self, periodic=False):
        if self._stop.is_set():
            return
        for rel in self.coordinator.storage.all_releases():
            rid = rel["id"]
            sources = self.coordinator.due_sources(rid, periodic=periodic)
            if self.coordinator._take_pending(rid):
                sources = None
            if not self._stop.is_set() and (sources is None or sources):
                self.coordinator.request_refresh(rid, sources=sources)

    def stop(self):
        self._stop.set()
        self.wake.set()
        if self._thread is not None:
            self._thread.join(timeout=5)


def make_server(host: str = "0.0.0.0", port: int = 8080,
                start_scheduler: bool = True, *, listener: socket.socket | None = None) -> ThreadingHTTPServer:
    prefix = normalize_prefix(os.environ.get("FACTORY_APP_PATH"))
    data_dir = os.environ.get("FA_DATA_DIR") or DEFAULT_DB
    os.makedirs(data_dir, exist_ok=True)
    storage = Storage(os.path.join(data_dir, "feature-atlas.db"))
    jira_client = jira.JiraClient()
    gh_client = github.GithubClient()
    FeatureAtlasHandler.prefix = prefix
    FeatureAtlasHandler.storage = storage
    FeatureAtlasHandler.jira_client = jira_client
    FeatureAtlasHandler.gh_client = gh_client
    FeatureAtlasHandler.settings = IntegrationSettings(data_dir)
    coordinator = RefreshCoordinator(storage, FeatureAtlasHandler.integration_clients)
    FeatureAtlasHandler.coordinator = coordinator
    if listener is None:
        server = ThreadingHTTPServer((host, port), FeatureAtlasHandler)
    else:
        address = listener.getsockname()
        server = ThreadingHTTPServer(address, FeatureAtlasHandler, bind_and_activate=False)
        server.socket.close()
        server.socket = listener
        server.server_name = socket.getfqdn(address[0])
        server.server_port = address[1]
    server.storage = storage  # exposed for tests/gates
    server.coordinator = coordinator
    if start_scheduler:
        server.scheduler = _Scheduler(coordinator)
        server.scheduler.start()
        _orig_shutdown = server.shutdown

        def _shutdown_and_stop():
            if getattr(server, "scheduler", None) is not None:
                server.scheduler.stop()
            _orig_shutdown()

        server.shutdown = _shutdown_and_stop
    return server


def main(listener=None):
    logging.basicConfig(level=logging.INFO,
                        format="%(asctime)s %(name)s %(levelname)s %(message)s")
    server = make_server(listener=listener)
    log.info("Feature Atlas listening on 0.0.0.0:%s prefix=%r",
             server.server_address[1], FeatureAtlasHandler.prefix)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if getattr(server, "scheduler", None) is not None:
            server.scheduler.stop()
        server.storage.close()


if __name__ == "__main__":
    with listener:
        main(listener)
