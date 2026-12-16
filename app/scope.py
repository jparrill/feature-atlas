"""Jira scope domain: discovery, scope rules, release targets and map.

Public seam: pure functions operating on plain issue dicts and a client
callable ``fetch(key) -> dict`` (see :mod:`app.jira`), so the scope rules can
be tested against controlled fixtures without HTTP or storage.

Scope rules (see spec §4.4 and decisions §6.1):

* A directly introduced reference is a root (``origin="root"``): in scope.
* A formal Jira hierarchy descendant (``parent``) is in scope.
* Explicit links never add scope by themselves: documentation (``documents`` /
  ``is documented by``) is "related documentation", a generic ``relates to``
  is a related link, ``split to`` / ``split from`` are splits.
* Directed ``blocks`` links are external dependencies: visible with direction,
  status and reason, but they never grow the scope. A generic or inverse link
  is never presented as an incoming blocker.
* Sharing a Jira release with the project does not incorporate a ticket.
* Manual additions are in scope and survive re-discovery, independently of
  the discovered relations.
* One identity per issue in shared aggregates; multiple paths are kept as
  edges, cycles are controlled during expansion.
* Jira release targets keep their original values; the configured release is
  never modified by a Jira update.
"""

from __future__ import annotations

import re
from typing import Callable, Iterable, Mapping

# Relation names as returned by Jira (``issuelinks[].type.name``). The
# outgoing label is the one recorded on the source issue; the incoming label
# is shown on the destination side.
DOC_OUT = "documents"
DOC_IN = "is documented by"
BLOCKS_OUT = "blocks"
BLOCKS_IN = "is blocked by"
RELATES = "relates to"
SPLIT_OUT = "split to"
SPLIT_IN = "split from"

# Target-version assessment states for a release against the configured one.
TARGET_OK = "ok"            # includes the configured release
TARGET_MISSING = "missing"  # complete query, no target value
TARGET_MISMATCH = "mismatch"  # has targets, none is the configured release
TARGET_MULTI = "multi"      # several targets; ``includes_project`` disambiguates
TARGET_UNKNOWN = "unknown"  # the target could not be queried / no coverage


def link_category(name: str | None) -> str:
    """Classify a Jira issue link by its relation name.

    Returns one of ``doc``, ``blocks``, ``relates``, ``split`` or ``other``.
    Only a directed ``blocks`` relation is ever presented as a blocker; a
    generic or inverse link is a related link.
    """
    name = (name or "").lower()
    if name in (DOC_OUT, DOC_IN):
        return "doc"
    if name in (BLOCKS_OUT, BLOCKS_IN):
        return "blocks"
    if name in (RELATES,):
        return "relates"
    if name in (SPLIT_OUT, SPLIT_IN):
        return "split"
    return "other"


def extract_targets(issue: Mapping) -> tuple[bool, list[str]]:
    """Return ``(complete, values)`` for a Jira issue's release targets.

    ``complete`` is False when the target fields are absent from the response
    (the query could not verify them): the absence of a field is not an empty
    list. ``values`` keeps the original release strings, order preserved,
    duplicates removed.
    """
    raw = None
    if isinstance(issue, Mapping):
        raw = issue.get("target_versions")
    if raw is None:
        return False, []
    values: list[str] = []
    seen: set[str] = set()
    for v in raw:
        v = str(v).strip()
        if v and v not in seen:
            seen.add(v)
            values.append(v)
    return True, values


def release_version(value: str) -> str:
    """Compare OCP and OpenShift aliases without collapsing distinct patch or stream names."""
    match = re.fullmatch(r"(?:(?:ocp|openshift)[ -]+)?(\d+\.\d+(?:\.\d+)?)",
                         value.strip(), re.IGNORECASE)
    return match[1] if match else value


def assess_targets(complete: bool, values: list[str], project_release: str) -> dict:
    """Assess release targets against the configured release.

    Returns a dict with ``state`` (one of the ``TARGET_*`` constants),
    ``values`` and ``includes_project``. The configured release is only
    compared, never written anywhere.
    """
    version = release_version(project_release)
    includes = complete and any(release_version(v) == version for v in values)
    if not complete:
        state = TARGET_UNKNOWN
    elif not values:
        state = TARGET_MISSING
    elif len(values) == 1:
        state = TARGET_OK if includes else TARGET_MISMATCH
    else:
        state = TARGET_MULTI
    return {
        "state": state,
        "values": list(values),
        "includes_project": includes,
    }


def _issue_payload(client: Callable[[str], Mapping], key: str) -> dict:
    """Normalize one fetched issue into the app's internal shape.

    A per-key fetch failure is recorded, not fatal: the issue is kept with an
    ``error`` so the rest of the discovery can proceed.
    """
    try:
        data = client(key)
    except Exception as exc:  # noqa: BLE001 - discovery must never lose the config
        return {"key": key, "title": None, "status": None, "type": None,
                "url": None, "error": str(exc), "parent": None,
                "links": [], "target_versions": None, "dev_links": []}
    links = []
    for ln in data.get("links", []) or []:
        links.append({
            "key": ln.get("key"),
            "name": ln.get("name"),
            "outgoing": bool(ln.get("outgoing", True)),
        })
    return {
        "key": data.get("key", key),
        "title": data.get("title"),
        "assignee": data.get("assignee"),
        "status": data.get("status"),
        "type": data.get("type"),
        "url": data.get("url"),
        "error": None,
        "parent": data.get("parent"),
        "links": links,
        "links_read": data.get("links_read", True),
        "dev_read": data.get("dev_read", True),
        "target_versions": data.get("target_versions"),
        "dev_links": data.get("dev_links") or [],
    }


def discover(client: Callable[[str], Mapping],
             list_children: Callable[[str], list],
             roots: Iterable[str],
             manual: Iterable[str] = (),
             max_nodes: int = 500) -> dict:
    """Discover the Jira graph reachable from the roots.

    ``client`` fetches one full issue by key; ``list_children`` returns the
    formal hierarchy children of a key (Jira ``parent = KEY`` search).
    ``roots`` are the scope references (initial OCPSTRATs plus later manual
    additions); ``manual`` are explicit user additions that must stay in scope
    whatever the discovered relations say. Only the formal hierarchy adds
    scope; explicit links are recorded but never incorporate an issue. The
    traversal is breadth-first, cycle-safe and bounded by ``max_nodes``.

    Returns ``{"issues": {key: issue}, "edges": [edge, ...]}`` where each edge
    is ``{"from": key, "to": key, "kind": "child"|"doc"|"blocks"|"relates"|
    "split", "outgoing": bool}``.
    """
    issues: dict[str, dict] = {}
    edges: list[dict] = []
    edge_seen: set[tuple[str, str, str, bool]] = set()

    def add_edge(a: str, b: str, kind: str, outgoing: bool):
        if not b:
            return
        marker = (a, b, kind, outgoing)
        if marker in edge_seen:
            return
        edge_seen.add(marker)
        edges.append({"from": a, "to": b, "kind": kind, "outgoing": outgoing})

    # Finish the hierarchy before spending the remaining budget on direct
    # links. A related issue can also be a descendant of a later root.
    queue = dict.fromkeys(k.strip() for k in [*roots, *manual] if k and k.strip())
    related = {}
    complete = True
    while queue:
        key = next(iter(queue))
        del queue[key]
        if len(issues) >= max_nodes:
            complete = False
            break
        issue = _issue_payload(client, key)
        issues[key] = issue
        try:
            kids = list_children(key)
        except Exception:  # noqa: BLE001 - partial coverage, not a crash
            complete = False
            kids = []
        for child in kids:
            add_edge(key, child, "child", True)
            if child and child not in issues:
                queue[child] = None
        for ln in issue["links"]:
            kind = link_category(ln["name"])
            add_edge(key, ln["key"], kind, ln["outgoing"])
            if ln["key"]:
                related[ln["key"]] = None
    for key in related:
        if key in issues:
            continue
        if len(issues) >= max_nodes:
            complete = False
            break
        issues[key] = _issue_payload(client, key)

    return {"issues": issues, "edges": edges,
            "complete": complete and not queue and
             not any(i.get("error") for i in issues.values())}


def merge_partial(previous: Mapping, current: Mapping) -> dict:
    """Keep earlier evidence until a complete pass can confirm removals."""
    issues = dict(previous["issues"])
    for key, issue in current["issues"].items():
        old = issues.get(key)
        if old and not old.get("error"):
            if issue.get("error"):
                continue
            issue = dict(issue)
            for field in ("links", "dev_links"):
                issue[field] = issue[field] + [link for link in old.get(field, [])
                                               if link not in issue[field]]
        issues[key] = issue
    edges = {(e["from"], e["to"], e["kind"], e["outgoing"]): e
             for graph in (previous, current) for e in graph["edges"]}
    return {"issues": issues, "edges": list(edges.values()), "complete": False}


def compute_scope(discovery: Mapping,
                  roots: Iterable[str],
                  manual: Iterable[str] = ()) -> dict[str, dict]:
    """Derive per-issue scope from a discovery.

    Returns ``{key: {"in_scope": bool, "paths": [...], "origin": str}}``:

    * ``origin`` is ``root`` for directly introduced references, ``manual``
      for user additions, ``descendant`` for hierarchy children.
    * ``in_scope`` is True for roots, descendants and manual additions only.
      Related documentation, generic links, splits and dependencies never set
      it, and a shared Jira release is not evidence of scope.
    * ``paths`` keeps every route by which the issue was reached, so a bug
      reached both as a root and under an epic keeps both.
    """
    roots = {(r or "").strip() for r in roots if (r or "").strip()}
    manual = {(m or "").strip() for m in manual if (m or "").strip()}
    issues = discovery["issues"]
    children: dict[str, list[str]] = {}
    for e in discovery["edges"]:
        if e["kind"] == "child":
            # edge from parent to child; only scope members nest in the map
            children.setdefault(e["from"], []).append(e["to"])

    scope: dict[str, dict] = {
        k: {"in_scope": False, "paths": [], "origin": None}
        for k in issues
    }

    def mark(key: str, origin: str, path: list[str]):
        entry = scope.get(key)
        if entry is None:
            return
        entry["in_scope"] = True
        if origin == "root" and entry["origin"] != "root":
            entry["origin"] = origin
        elif origin == "manual" and entry["origin"] is None:
            entry["origin"] = origin
        elif entry["origin"] is None:
            entry["origin"] = origin
        p = tuple(path)
        if p not in {tuple(x) for x in entry["paths"]}:
            entry["paths"].append(list(path))

    for r in sorted(roots):
        if r in issues:
            mark(r, "root", [r])
    for m in sorted(manual):
        if m in issues:
            mark(m, "manual", [m])

    # BFS over hierarchy children from every scope entry.
    seen: set[str] = set()
    frontier: list[tuple[str, list[str]]] = []
    for k in sorted(issues):
        if scope[k]["in_scope"]:
            frontier.append((k, [k]))
    while frontier:
        key, path = frontier.pop(0)
        for child in children.get(key, []):
            mark(child, "descendant", path + [child])
            if child not in seen:
                seen.add(child)
                frontier.append((child, path + [child]))

    return scope


def build_map(discovery: Mapping, scope: Mapping, project_release: str) -> dict:
    """Build the public, navigable map projection of the graph.

    The map is a list of initiatives (roots). Each initiative carries its
    children (hierarchy descendants in scope), its related items
    (documentation and generic links, out of scope by default) and its
    external blockers. Every issue node carries key, title, status, type,
    targets and its canonical URL, which is independent of any expansion.
    """
    issues = discovery["issues"]
    in_scope = {k for k, v in scope.items() if v["in_scope"]}
    roots = {k for k, v in scope.items() if v["origin"] == "root"}
    manual = {k for k, v in scope.items() if v["origin"] == "manual"}

    children: dict[str, list[str]] = {}
    related: dict[str, list[dict]] = {}
    blockers: dict[str, list[dict]] = {}
    for e in discovery["edges"]:
        if e["kind"] == "child":
            children.setdefault(e["from"], []).append(e["to"])
        elif e["kind"] == "blocks":
            if e["outgoing"]:
                # e.from blocks e.to: e.to is affected by an external blocker
                blockers.setdefault(e["to"], []).append({
                    "key": e["from"],
                    "direction": "incoming",
                    "status": (issues.get(e["from"]) or {}).get("status"),
                    "reason": "open external dependency",
                    "url": (issues.get(e["from"]) or {}).get("url"),
                })
            else:
                # e.from is blocked by e.to
                blockers.setdefault(e["from"], []).append({
                    "key": e["to"],
                    "direction": "incoming",
                    "status": (issues.get(e["to"]) or {}).get("status"),
                    "reason": "open external dependency",
                    "url": (issues.get(e["to"]) or {}).get("url"),
                })
        elif e["kind"] in ("doc", "relates", "split", "other"):
            # Related items are shown on the scope-relevant side, pointing to
            # the related (usually out-of-scope) issue, regardless of the
            # Jira link direction.
            if e["from"] in in_scope or e["from"] in manual:
                related.setdefault(e["from"], []).append(
                    {"key": e["to"], "kind": e["kind"]})
            else:
                related.setdefault(e["to"], []).append(
                    {"key": e["from"], "kind": e["kind"]})

    def node(key: str, with_children: bool = True, seen=frozenset()) -> dict:
        i = issues.get(key, {})
        complete, values = extract_targets(i)
        targets = assess_targets(complete, values, project_release)
        out = {
            "key": key,
            "title": i.get("title"),
            "assignee": i.get("assignee"),
            "status": i.get("status"),
            "type": i.get("type"),
            "error": i.get("error"),
            "url": i.get("url"),
            "targets": targets,
            "blockers": blockers.get(key, []),
            "in_scope": key in in_scope,
            "manual": key in manual,
        }
        if with_children:
            path = seen | {key}
            out["children"] = [node(c, True, path)
                               for c in children.get(key, [])
                               if c in in_scope and c not in path]
            links = dict.fromkeys((r["key"], r["kind"]) for r in related.get(key, []))
            out["related"] = [dict(node(k, False), kind=kind) for k, kind in links]
        return out

    # A manual addition that is also a hierarchy descendant is not a new
    # initiative root: it keeps its single identity under its epic and is
    # counted once. Only roots (and manual additions that are not reachable
    # by hierarchy) become initiatives.
    descendant_keys = set()
    for e in discovery["edges"]:
        if e["kind"] == "child":
            descendant_keys.add(e["to"])
    initiative_keys = {k for k in roots}
    for m in manual:
        if m not in descendant_keys:
            initiative_keys.add(m)

    return {"initiatives": [node(r) for r in sorted(initiative_keys)]}


def scope_counts(map_data: Mapping) -> dict:
    """Public, deduplicated counts over the scope.

    One identity per issue across all initiatives and levels (the tree is
    walked recursively); related items are counted separately and never enter
    the scope total.
    """
    scope_keys: set[str] = set()
    related_keys: set[str] = set()

    def walk(node: Mapping):
        scope_keys.add(node["key"])
        for ch in node.get("children", []):
            walk(ch)
        for rel in node.get("related", []):
            related_keys.add(rel["key"])

    for init in map_data.get("initiatives", []):
        walk(init)
    related_keys -= scope_keys
    return {
        "scope_total": len(scope_keys),
        "related_total": len(related_keys),
        "initiatives_total": len(map_data.get("initiatives", [])),
    }
