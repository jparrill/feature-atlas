"""PR association domain: Jira-key extraction, provenance and verification.

Public seam: pure functions over plain PR dicts (the sanitized shape from
:mod:`app.github`) and issue keys, so the association rules can be tested
without HTTP.

Association sources, in priority order (spec §4.5):

1. Jira development links (explicit): an issue's recorded link to a PR.
2. Exact Jira-key references in a PR title or body (discovered): a textual
   match with word-boundary semantics, so ``CNTRLPLANE-520`` never matches
   ``CNTRLPLANE-5200``.

A textual match is *evidence* of an association; it never determines by
itself that a PR is required for delivery (spec §4.5).

Verification states (spec §4.5):

* ``unverified``  — the source has not been queried yet.
* ``absent``      — a complete, sufficiently covered query found no link.
* ``unverifiable``— the query could not be completed (permissions, errors,
  partial responses, request limits, truncated results). A limited, partial
  or unauthorized search is never presented as ``absent``.
* ``verified``    — an association exists and its provenance is known.
"""

from __future__ import annotations

import re
from typing import Callable, Iterable, Mapping

# Verification states.
UNVERIFIED = "unverified"
ABSENT = "absent"
UNVERIFIABLE = "unverifiable"
VERIFIED = "verified"

# Provenance kinds.
PROV_DEV_LINK = "dev_link"      # explicit Jira development link
PROV_TEXT = "text"              # exact Jira key in PR title or body

# Jira key shape: PROJECT-NUMBERS. Word boundaries are enforced so a key is
# matched as a whole token: CNTRLPLANE-5200 does not match inside
# CNTRLPLANE-52000, and CNTRLPLANE-520 does not match CNTRLPLANE-5200.
_KEY_RE = re.compile(r"^[A-Z][A-Z0-9]+-\d+$")


def extract_jira_keys(text: str) -> set[str]:
    """Extract whole Jira keys from free text (title or body).

    A key must be delimited on both sides by a non-key character (start/end,
    whitespace, punctuation), so partial or embedded matches are rejected:
    ``CNTRLPLANE-520`` does not match ``CNTRLPLANE-5200`` and
    ``CNTRLPLANE-5200`` does not match ``CNTRLPLANE-52000``.
    """
    if not text:
        return set()
    found: set[str] = set()
    for m in re.finditer(r"\b([A-Z][A-Z0-9]+-\d+)\b", text):
        candidate = m.group(1)
        if _KEY_RE.match(candidate):
            found.add(candidate)
    return found


def pr_references_keys(pr: Mapping) -> set[str]:
    """All Jira keys referenced by a PR's title and body."""
    return extract_jira_keys(pr.get("title") or "") | \
        extract_jira_keys(pr.get("body") or "")


def _association(pr: Mapping, key: str, provenance: list[str]) -> dict:
    return {
        "repo": pr["repo"],
        "number": pr["number"],
        "key": key,
        "provenance": list(dict.fromkeys(provenance)),
    }


def build_associations(prs: Iterable[Mapping],
                       dev_links: Mapping[str, list[dict]],
                       keys: Iterable[str]) -> dict:
    """Build the logical association map.

    ``prs`` are the known/sanitized PRs. ``dev_links`` maps an issue key to a
    list of PR references (``{"repo": .., "number": ..}``) recorded as Jira
    development links. ``keys`` are the issue keys to associate (the scope).

    Returns ``{key: [association, ...]}`` where each association is
    ``{"repo", "number", "key", "provenance": ["dev_link"|"text", ...]}``.
    Multiple evidences for the same (key, repo, number) are merged into one
    logical association keeping every provenance (spec §4.5).
    """
    keys = {(k or "").strip() for k in keys if (k or "").strip()}
    # (key, repo, number) -> set of provenances
    assoc: dict[tuple[str, str, int], set[str]] = {}

    # 1. Explicit Jira development links.
    for key, links in dev_links.items():
        k = (key or "").strip()
        if k not in keys:
            continue
        for ln in links or []:
            repo = (ln.get("repo") or "").strip()
            number = ln.get("number")
            if not repo or number is None:
                continue
            assoc.setdefault((k, repo, int(number)), set()).add(PROV_DEV_LINK)

    # 2. Exact key references in PR titles and bodies (discovered).
    for pr in prs:
        refs = pr_references_keys(pr)
        repo = (pr.get("repo") or "").strip()
        number = pr.get("number")
        if not repo or number is None:
            continue
        for k in refs & keys:
            assoc.setdefault((k, repo, int(number)), set()).add(PROV_TEXT)

    out: dict[str, list[dict]] = {}
    for (k, repo, number), prov in sorted(assoc.items()):
        out.setdefault(k, []).append(
            {"repo": repo, "number": number,
             "provenance": sorted(prov)})
    return out


def association_state(association: Mapping | None,
                      coverage: Mapping | None) -> str:
    """Public state for an issue's PR associations.

    ``coverage`` is ``{"complete": bool}`` for the queries run for this
    issue. ``None`` association + incomplete coverage => ``unverifiable``;
    ``None`` + complete => ``absent``; present => ``verified``; never
    queried => ``unverified``.
    """
    if coverage is None:
        return UNVERIFIED
    if association:
        return VERIFIED
    return ABSENT if coverage.get("complete") else UNVERIFIABLE


def pr_node(pr: Mapping, associations: list[dict]) -> dict:
    """Project one PR into the public map node.

    Carries identity (repo, number, canonical url), base branch, one of the
    four states (draft/open/merged/closed), and the *available* review, CI,
    conflict and block signals — each ``None`` when not available, never
    presented as satisfied. Provenance comes from the associations.
    """
    prov = sorted({p for a in associations for p in (a.get("provenance") or [])})
    return {
        "kind": "pr",
        "repo": pr.get("repo"),
        "number": pr.get("number"),
        "url": pr.get("url"),
        "title": pr.get("title"),
        "base_ref": pr.get("base_ref"),
        "head_ref": pr.get("head_ref"),
        "author": pr.get("user"),
        "assignees": pr.get("assignees") or [],
        "requested_reviewers": pr.get("requested_reviewers") or [],
        "state": pr.get("state"),
        "merged": pr.get("merged"),
        "draft": pr.get("draft"),
        "review": pr.get("review"),
        "checks": pr.get("checks"),
        "conflict": pr.get("conflict"),
        "blockers": _blockers(pr),
        "provenance": prov,
        "keys": sorted({a.get("key") for a in associations if a.get("key")}),
        "updated_at": pr.get("updated_at"),
    }


def _blockers(pr: Mapping) -> list[dict]:
    """Block signals: CI failure and unresolved conflict, when known."""
    out: list[dict] = []
    checks = pr.get("checks")
    if isinstance(checks, dict):
        failure = (checks.get("statuses") or {}).get("failure")
        if failure:
            out.append({"kind": "ci", "reason": "CI fallida"})
    conflict = pr.get("conflict")
    if conflict is True:
        out.append({"kind": "conflict", "reason": "conflictos de fusión"})
    return out


def attach_prs(map_data: Mapping, prs: Mapping,
               associations: Mapping, coverage: Mapping) -> Mapping:
    """Attach PR nodes and association states onto existing issue nodes.

    ``prs`` maps ``"repo#number"`` to a PR dict (already enriched with
    review/checks/conflict). ``associations`` maps an issue key to its
    association list. ``coverage`` maps an issue key to
    ``{"complete": bool}``.

    Each PR keeps a single identity (repo, number) and is counted once in the
    aggregate even when associated to several issues (spec §4.4 / AC-14).
    The returned map is a new dict; the input is not mutated.
    """
    prs = prs or {}
    associations = associations or {}
    coverage = coverage or {}
    shared = {}
    for key, links in associations.items():
        for link in links:
            shared.setdefault((link["repo"], link["number"]), set()).add(key)

    def clone(node: Mapping) -> dict:
        out = dict(node)
        out["children"] = [clone(c) for c in node.get("children", [])]
        out["related"] = [clone(r) for r in node.get("related", [])]
        assoc = associations.get(node["key"], [])
        out["prs"] = [pr_node(prs[f"{a['repo']}#{a['number']}"], [a])
                      for a in assoc if f"{a['repo']}#{a['number']}" in prs]
        for pr in out["prs"]:
            pr["keys"] = sorted(shared[pr["repo"], pr["number"]])
        cov = coverage.get(node["key"])
        # State: verified if any PR association, else absent/unverifiable.
        if cov is None:
            out["pr_state"] = UNVERIFIED
        elif out["prs"]:
            out["pr_state"] = VERIFIED
        else:
            out["pr_state"] = ABSENT if cov.get("complete") else UNVERIFIABLE
        return out

    return {"initiatives": [clone(i) for i in map_data.get("initiatives", [])]}


def pr_counts(map_data: Mapping) -> dict:
    """Deduplicated PR counts over the map (one identity per repo#number)."""
    seen: set[tuple[str, int]] = set()

    def walk(node: Mapping):
        for pr in node.get("prs", []):
            seen.add((pr["repo"], pr["number"]))
        for ch in node.get("children", []):
            walk(ch)
        for rel in node.get("related", []):
            walk(rel)

    for init in map_data.get("initiatives", []):
        walk(init)
    return {"pr_total": len(seen)}
