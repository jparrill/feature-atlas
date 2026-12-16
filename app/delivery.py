"""Delivery domain: per-element delivery condition and attention reasons.

Public seam: pure functions operating on a single Jira issue (the sanitized
shape from :mod:`app.scope`), its PR associations, the sanitized PRs (from
:mod:`app.github`), the configured release and the release-branch
correspondence evidence, so the rules can be tested against controlled
fixtures without HTTP or storage.

Delivery is a condition observable per element, independent of the Jira
progress percentage (spec §4.9). There is no second global delivery
percentage (spec §7).

Rules (spec §4.9, decisions §5.5 / §5.4, provisional D-04..D-06):

* Story / Task: delivery requires the Jira completion state (``Closed``)
  AND, when the element has PRs whose necessity is known, every necessary
  PR merged in a destination valid for the release.
* OCPBUGS (Bug, OCPBUGS prefix): the Jira condition is ``Done`` or
  ``Verified`` (its own workflow); the PR condition is the same.
* A task legitimately without PR is finished at its Jira completion state
  without any manual mark: the ONLY evidence that proves the condition is a
  complete, sufficiently covered search that found no PR (coverage complete
  and no associations). An empty or failed query never proves it (D-04).
* A textual reference (or any association) never makes a PR mandatory by
  itself (spec §4.5). When the necessity of a PR, the legitimacy of a
  no-PR task, or the release-branch correspondence is uncertain, delivery is
  presented as ``unverifiable`` — never as a delivery claim, and the Jira
  state remains visible (AC-28).
* A merge in a branch incompatible with the release, or a pending necessary
  backport, prevents crediting delivery and the reason is shown (AC-27).

Provisional, subject to human review: the necessity classifier (D-05), the
release-branch correspondence (D-06) and the no-PR evidence rule (D-04)
remain domain decisions; this module only applies the evidence supplied to
it and reports ``unverifiable`` wherever that evidence is missing.
"""

from __future__ import annotations

from typing import Mapping

# Delivery states (spec §4.9).
DELIVERED = "delivered"                # Entregada / Terminada
PENDING_JIRA = "pending_jira"          # Pendiente de Jira
PENDING_PR = "pending_pr"              # Entrega pendiente (PR)
BRANCH_INCOMPATIBLE = "branch_incompatible"  # Rama incompatible
BACKPORT_PENDING = "backport_pending"  # Entrega pendiente de backport
WITHOUT_PR = "without_pr"              # Terminada sin PR
UNVERIFIABLE = "unverifiable"          # No verificable

# Jira completion states per work type (mirrors app.progress, but kept here
# so delivery is self-contained and testable at its own seam).
_STORY_TASK_COMPLETED = frozenset({"Closed"})
_OCPBUGS_COMPLETED = frozenset({"Done", "Verified"})

OCPBUGS_PREFIX = "OCPBUGS"


def _is_ocpbugs(key: str | None) -> bool:
    return bool(key) and key.upper().startswith(OCPBUGS_PREFIX)


def jira_completed(issue: Mapping) -> bool:
    """True when the issue is in its type's Jira completion state.

    Story/Task require ``Closed``; OCPBUGS bugs use ``Done``/``Verified``.
    The result depends exclusively on the Jira state and type; PR, review,
    CI or branch data never enters it (spec §4.8).
    """
    type_ = issue.get("type")
    status = issue.get("status")
    key = issue.get("key")
    if type_ in ("Story", "Task"):
        return status in _STORY_TASK_COMPLETED
    if type_ == "Bug":
        # Only OCPBUGS-prefixed bugs use the Done/Verified workflow; any
        # other bug type without a validated rule is not classified
        # completed (it stays pending classification, like progress).
        return _is_ocpbugs(key) and status in _OCPBUGS_COMPLETED
    return False


def _pr_ident(repo: str, number: int) -> str:
    return f"{repo}#{number}"


def assess_delivery(issue: Mapping,
                    associations: Mapping[str, list[dict]],
                    prs: Mapping[str, dict],
                    release: str,
                    correspondence: Mapping[str, Mapping[str, str]],
                    coverage: Mapping[str, dict] | None = None,
                    necessary: Mapping[str, list[str]] | None = None) -> dict:
    """Assess the delivery condition for one element.

    ``associations`` maps an issue key to its association list
    (``[{"repo", "number", "provenance"}]``). ``prs`` maps ``"repo#number"``
    to a sanitized PR dict. ``release`` is the configured release
    (e.g. ``"4.19"``). ``correspondence`` maps a repository to
    ``{release: valid_base_ref}`` — the per-repository evidence that a
    destination is valid for the release (D-06); a repository or release
    absent from it has no established valid destination. ``coverage`` maps
    an issue key to ``{"complete": bool}`` for the PR queries run for it.
    ``necessary`` maps an issue key to the explicit list of PR identities
    (``"repo#number"``) that are mandatory for delivery; it is the domain
    decision supplied from outside (D-05). When absent, no PR is known to
    be mandatory.

    Returns ``{"state", "jira_completed", "pending_prs", "reasons"}`` where
    ``reasons`` is a list of ``{"kind", "reason"}`` attention explanations
    (branch mismatch, backport, unverifiable necessity, etc.).
    """
    coverage = coverage or {}
    necessary = necessary or {}
    key = issue.get("key")
    completed = jira_completed(issue)
    workflow = "ocpbugs" if _is_ocpbugs(key) else "generic"

    mandatory = necessary.get(key, []) or []
    assoc = associations.get(key, []) or []
    # The issue's associated PRs, deduplicated by identity.
    ids: list[str] = []
    for a in assoc:
        ident = _pr_ident(a["repo"], a["number"])
        if ident not in ids:
            ids.append(ident)
    # Working set of PRs whose merge is required for delivery: an explicit
    # domain decision (``necessary``) when provided, otherwise the associated
    # PRs (spec §4.9 table treats the associated PRs as the necessary set).
    required = list(mandatory) if mandatory else ids

    reasons: list[dict] = []
    pending_prs: list[str] = []

    def valid_base(repo: str, base: str) -> bool:
        repo_map = correspondence.get(repo)
        if not repo_map:
            return False
        return repo_map.get(release) == base

    if not required:
        # No associated PRs and no mandatory PRs.
        cov = coverage.get(key)
        if cov is not None and cov.get("complete"):
            # A complete, sufficiently covered search found nothing: the work
            # is legitimately without PR (the only evidence that proves it).
            if completed:
                return {"state": WITHOUT_PR, "jira_completed": True,
                        "workflow": workflow,
                        "pending_prs": [], "reasons": reasons}
            return {"state": PENDING_JIRA, "jira_completed": False,
                    "workflow": workflow,
                    "pending_prs": [], "reasons": reasons}
        # No coverage (never queried) or incomplete coverage: absence is not
        # evidence of a legitimate no-PR task.
        reasons.append({"kind": "unverifiable",
                        "reason": "no se pudo verificar si requiere PR"})
        if not completed:
            return {"state": PENDING_JIRA, "jira_completed": False,
                    "workflow": workflow,
                    "pending_prs": [], "reasons": reasons}
        return {"state": UNVERIFIABLE, "jira_completed": True,
                "workflow": workflow,
                "pending_prs": [], "reasons": reasons}

    # A set of PRs whose merge is required for delivery is known (explicit
    # domain decision, or the associated PRs per spec §4.9). Every one must
    # be merged in a destination valid for the release.
    unverifiable_reason = None
    for ident in required:
        pr = prs.get(ident)
        if pr is None:
            # A required PR we cannot see: cannot verify delivery.
            unverifiable_reason = f"PR obligatorio no visible: {ident}"
            pending_prs.append(ident)
            continue
        base = pr.get("base_ref")
        if pr.get("state") == "merged":
            if valid_base(pr["repo"], base):
                continue
            pending_prs.append(ident)
            if correspondence.get(pr["repo"]):
                # The repository has established correspondence and this
                # branch is not the valid one: a concrete incompatibility.
                reasons.append({"kind": "branch",
                                "reason": (f"fusionado solo en rama "
                                           f"incompatible: {base}")})
            else:
                # No correspondence evidence for this repository/release:
                # a valid destination cannot be established at all.
                unverifiable_reason = (
                    f"correspondencia release-rama no establecida para "
                    f"{pr['repo']} (rama {base})")
            continue
        # Not merged (open, draft, closed-without-merge).
        pending_prs.append(ident)
        if pr.get("state") in ("open", "draft"):
            if not valid_base(pr["repo"], base):
                # No valid destination for this repository/release is
                # established: the destination question is unresolved.
                unverifiable_reason = (
                    f"destino válido no establecido para {pr['repo']} "
                    f"(rama {base})")
            elif isinstance(base, str) and base.startswith("release-"):
                # Open/draft on a release-branch destination: a pending
                # backport for the release (AC-27, §4.9).
                reasons.append({"kind": "backport",
                                "reason": (f"backport pendiente en "
                                           f"{pr['repo']} (rama {base})")})
            else:
                reasons.append({"kind": "pending",
                                "reason": (f"PR no fusionado: {ident} "
                                           f"(rama {base})")})
        else:  # closed without merging
            reasons.append({"kind": "closed_unmerged",
                            "reason": f"PR cerrado sin fusionar: {ident}"})
    if not completed:
        return {"state": PENDING_JIRA, "jira_completed": False,
                "workflow": workflow,
                "pending_prs": pending_prs, "reasons": reasons}
    if unverifiable_reason:
        reasons.append({"kind": "unverifiable",
                        "reason": unverifiable_reason})
        return {"state": UNVERIFIABLE, "jira_completed": True,
                "workflow": workflow,
                "pending_prs": pending_prs, "reasons": reasons}
    if any(r.get("kind") == "branch" for r in reasons):
        return {"state": BRANCH_INCOMPATIBLE,
                "jira_completed": True, "workflow": workflow,
                "pending_prs": pending_prs, "reasons": reasons}
    if pending_prs:
        if any(r.get("kind") == "backport" for r in reasons):
            return {"state": BACKPORT_PENDING,
                    "jira_completed": True, "workflow": workflow,
                    "pending_prs": pending_prs, "reasons": reasons}
        return {"state": PENDING_PR, "jira_completed": True,
                "workflow": workflow,
                "pending_prs": pending_prs, "reasons": reasons}
    # All required PRs merged in valid destinations.
    return {"state": DELIVERED, "jira_completed": True,
            "workflow": workflow,
            "pending_prs": [], "reasons": reasons}


def compute_delivery(discovery: Mapping,
                     associations: Mapping[str, list[dict]],
                     prs: Mapping[str, dict],
                     coverage: Mapping[str, dict],
                     release: str,
                     correspondence: Mapping[str, Mapping[str, str]],
                     scope: Mapping | None = None,
                     necessary: Mapping[str, list[str]] | None = None) -> dict:
    """Assess delivery for every in-scope element.

    Returns ``{key: delivery_dict}``. Only elements in the provided
    ``scope`` map (``in_scope`` True) are assessed; when ``scope`` is absent
    every discovered issue is assessed.
    """
    issues = discovery.get("issues", {})
    if scope is not None:
        population = {k for k, v in scope.items() if v.get("in_scope")}
    else:
        population = set(issues.keys())
    out: dict[str, dict] = {}
    for key in sorted(population):
        issue = issues.get(key)
        if issue is None:
            continue
        out[key] = assess_delivery(issue, associations, prs, release,
                                   correspondence, coverage, necessary)
    return out
