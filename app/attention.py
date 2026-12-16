"""Attention domain: filters over the public map and attention reasons.

Public seam: pure functions operating on the public map projection (the
shape produced by :mod:`app.scope.build_map` and enriched with PRs by
:mod:`app.pr.attach_prs`), so the filters can be tested against controlled
map fixtures without HTTP, storage or sources.

The project view offers at least three filters (spec §4.11):

* **Objetivos ausentes** (``missing_targets``): epics (and any element)
  whose absence of a release target could be *confirmed* — a complete query
  found no target value (state ``missing``). A target that could not be
  queried (``unknown``), a mismatch or a multiple set is not a confirmed
  absence and is never returned by this filter.
* **Elementos bloqueados** (``blocked``): work with known blockers,
  including external dependencies that block it (``blocks`` edges).
* **PRs sin fusionar** (``unmerged_prs``): PRs in the draft, open or
  closed-without-merge states, each with its concrete state.

Every result keeps enough context to identify its initiative, epic or
associated ticket (the path of keys from the root to the element). The
filters are pure views: they never modify the persistent scope (the input
map is not mutated) and a filter's results never change what is in scope.

A lack of evidence is never presented as a confirmed block or absence.
"""

from __future__ import annotations

from typing import Mapping

# Filter names (public identifiers used by the view and the API).
FILTER_MISSING_TARGETS = "missing_targets"
FILTER_BLOCKED = "blocked"
FILTER_UNMERGED_PRS = "unmerged_prs"

# The target states that are NOT confirmed absences (spec §4.10): a
# mismatch, a multiple set or an unqueryable target is a different
# situation and must not be reported as "objetivo ausente".
_NON_ABSENT_TARGET_STATES = frozenset(
    {"ok", "mismatch", "multi", "unknown"})

# The PR states that count as "sin fusionar" (spec §4.11): draft, open and
# closed without merging. ``merged`` is the only excluded state.
_UNMERGED_PR_STATES = frozenset({"draft", "open", "closed"})


def _unmerged_reason(state: str) -> str:
    return {
        "draft": "PR en borrador sin fusionar",
        "open": "PR abierto sin fusionar",
        "closed": "PR cerrado sin fusionar",
    }.get(state, "PR sin fusionar")


def _walk(node: Mapping, path: list[str]):
    """Yield ``(node, path)`` for the node and every descendant, where
    ``path`` is the list of keys from the root (inclusive) to the node.
    Related items are included in the walk (they carry targets, blockers
    and PRs too) but never change the scope."""
    yield node, path
    current = path + [node["key"]]
    for child in node.get("children", []):
        yield from _walk(child, current)
    for rel in node.get("related", []):
        yield from _walk(rel, current)


def filter_missing_targets(map_data: Mapping) -> list[dict]:
    """Confirmed target absences over the map.

    Returns ``[{"key", "context", "reason"}]`` where ``context`` is the
    path of keys from the initiative root to the element and ``reason``
    explains the confirmed absence. Only state ``missing`` qualifies.
    """
    out: list[dict] = []
    for init in map_data.get("initiatives", []):
        for node, path in _walk(init, []):
            targets = node.get("targets") or {}
            state = targets.get("state")
            if state in _NON_ABSENT_TARGET_STATES:
                continue
            if state != "missing":
                # Any other state (including a missing ``state`` key) is not
                # a confirmed absence: never reported by this filter.
                continue
            out.append({"key": node["key"],
                        "context": [node["key"]] if not path
                        else path + [node["key"]],
                        "reason": "objetivo ausente"})
    return out


def filter_blocked(map_data: Mapping) -> list[dict]:
    """Elements with known blockers over the map.

    Returns ``[{"key", "context", "reason", "blockers"}]``; ``blockers``
    keeps the full blocker list (direction, status, reason, url) so the
    view can explain each one.
    """
    out: list[dict] = []
    for init in map_data.get("initiatives", []):
        for node, path in _walk(init, []):
            blockers = node.get("blockers") or []
            if not blockers:
                continue
            out.append({"key": node["key"],
                        "context": [node["key"]] if not path
                        else path + [node["key"]],
                        "reason": "bloqueado por dependencia externa",
                        "blockers": list(blockers)})
    return out


def filter_unmerged_prs(map_data: Mapping) -> list[dict]:
    """PRs not merged over the map: draft, open and closed-without-merge.

    Returns ``[{"key", "context", "reason", "pr"}]`` where ``key`` and
    ``context`` identify the associated ticket and ``pr`` is the PR node
    (identity, state, url). Each PR is reported once per associated ticket
    (a PR shared by several tickets appears under each, keeping context).
    """
    out: list[dict] = []
    for init in map_data.get("initiatives", []):
        for node, path in _walk(init, []):
            for pr in node.get("prs", []):
                if pr.get("state") not in _UNMERGED_PR_STATES:
                    continue
                out.append({"key": node["key"],
                            "context": [node["key"]] if not path
                            else path + [node["key"]],
                            "reason": _unmerged_reason(pr.get("state")),
                            "pr": pr})
    return out


# Public registry of the available filters (name -> callable). The view and
# the API iterate this registry so new filters are added in one place.
FILTERS = {
    FILTER_MISSING_TARGETS: filter_missing_targets,
    FILTER_BLOCKED: filter_blocked,
    FILTER_UNMERGED_PRS: filter_unmerged_prs,
}
