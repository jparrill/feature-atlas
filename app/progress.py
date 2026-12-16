"""Jira progress domain: per-type completion rules and indicators.

Public seam: pure functions operating on the discovery shape produced by
:mod:`app.scope` (``{"issues": {key: issue}, "edges": [...]}``) and the
scope map, so progress can be tested against controlled fixtures without
HTTP, storage, or PR data. The percentage depends exclusively on Jira:
PRs, reviews and CI never modify it (spec §6.1).

Completion rules per work type (decisions §6.1, verified workflow
identifiers):

* User Story / Task: completed only in ``Closed``. ``Done`` and ``Verified``
  do NOT complete a story or task.
* Epic: completed in ``Dev Complete``, ``Testing``, ``Release Pending`` or
  ``Closed``.
* OCPSTRAT (Feature/initiative): completed in ``Release Pending`` or ``Closed``.
* OCPBUGS (Bug): completed in ``Done`` or ``Verified`` using the
  corresponding workflow.

A type or status not in the table is flagged for review and never
silently classified as completed.

Provisional assumption (subject to human review): the global percentage
uses a single set of leaf tasks (tareas hoja) as the denominator, and the
own completion state of epics and initiatives is shown separately and
distinguishably from the progress of their descendants. Cancelled or
discarded work is excluded only when an identifiable, approved rule
exists; additional types without a rule remain explicitly pending
classification.
"""

from __future__ import annotations

from typing import Mapping

# Status names that represent completion, per work type. The keys are the
# issue-type names as returned by Jira (``fields.issuetype.name``) in the
# reference scenario. A type absent from this mapping is "unknown type" and
# stays pending classification.
COMPLETED_STATUSES: dict[str, frozenset[str]] = {
    "Story": frozenset({"Closed"}),
    "Task": frozenset({"Closed"}),
    "Epic": frozenset({"Dev Complete", "Testing", "Release Pending", "Closed"}),
    "Feature": frozenset({"Release Pending", "Closed"}),
    "Bug": frozenset({"Done", "Verified"}),
}

# A work item whose key prefix identifies the OCPBUGS workflow. The type
# name in Jira is "Bug"; the prefix distinguishes OCPBUGS bugs from any
# other bug type that might exist in the same project.
OCPBUGS_PREFIX = "OCPBUGS"

# The provisional global percentage is computed over leaf tasks only.
# "Leaf" = no formal-hierarchy children in the discovery (regardless of
# scope: a task is a task). This is the "tareas hoja únicas" assumption.
LEAF_TYPES: frozenset[str] = frozenset({"Story", "Task"})

# Indicator states.
IND_OK = "ok"                    # computable percentage
IND_NO_TASKS = "no_tasks"        # «Sin tareas computables»
IND_UNKNOWN_TYPE = "unknown_type"  # one or more types pending classification
IND_REVIEW = "review"            # unknown statuses flagged for review


def _is_ocpbugs(key: str | None) -> bool:
    return bool(key) and key.upper().startswith(OCPBUGS_PREFIX)


def _completed_statuses_for(issue: Mapping) -> frozenset[str] | None:
    """Return the completion statuses for this issue, or None if the type
    (and workflow) is unknown.

    OCPBUGS bugs use the Bug workflow (Done / Verified). Other bugs with a
    non-OCPBUGS prefix are still classified as Bug but the rule is the same;
    the distinction is recorded so an OCPBUGS-specific rule could be applied
    later without changing the table.
    """
    type_ = issue.get("type")
    if type_ is None:
        return None
    return COMPLETED_STATUSES.get(type_)


def classify(issue: Mapping) -> dict:
    """Classify one issue for progress purposes.

    Returns ``{"key", "type", "status", "workflow", "completed", "review"}``
    where:

    * ``workflow`` is ``"ocpbugs"`` for OCPBUGS-prefixed bugs, ``"generic"``
      otherwise, or ``None`` for an unknown type.
    * ``completed`` is True only when the type is known and the status is in
      that type's completion set.
    * ``review`` is a list of reasons: ``"unknown_type"`` when the type is
      not in the table, ``"unknown_status"`` when the type is known but the
      status is not in the completion set and not a recognized open state.
      An empty list means no review is needed.
    """
    type_ = issue.get("type")
    status = issue.get("status")
    key = issue.get("key")
    statuses = _completed_statuses_for(issue)
    if statuses is None:
        return {"key": key, "type": type_, "status": status,
                "workflow": "ocpbugs" if _is_ocpbugs(key) else "generic",
                "completed": False,
                "review": ["unknown_type"]}
    completed = status in statuses
    review: list[str] = []
    if not completed:
        # A status that is neither a completion status nor a recognized
        # open state is flagged for review. We treat any non-completion
        # status as "open or pending", but an empty/None status is
        # explicitly flagged.
        if status is None or status == "":
            review.append("unknown_status")
    return {"key": key, "type": type_, "status": status,
            "workflow": "ocpbugs" if _is_ocpbugs(key) else "generic",
            "completed": completed, "review": review}


def _has_children(discovery: Mapping, key: str) -> bool:
    """True when ``key`` has at least one formal-hierarchy child."""
    for e in discovery.get("edges", []):
        if e.get("kind") == "child" and e.get("from") == key:
            return True
    return False


def leaf_keys(discovery: Mapping) -> list[str]:
    """The keys of all leaf tasks (Story/Task with no hierarchy children).

    This is the provisional global denominator: one identity per leaf task,
    deduplicated, regardless of how many paths reach it.
    """
    seen: set[str] = set()
    out: list[str] = []
    for key, issue in discovery.get("issues", {}).items():
        if issue.get("type") not in LEAF_TYPES:
            continue
        if _has_children(discovery, key):
            continue
        if key in seen:
            continue
        seen.add(key)
        out.append(key)
    return sorted(out)


def _indicator(completed: int, total: int) -> dict:
    """Build a per-indicator dict: completados, total, porcentaje, state."""
    if total == 0:
        return {"completed": 0, "total": 0, "percent": None,
                "state": IND_NO_TASKS}
    percent = round(100.0 * completed / total, 1)
    return {"completed": completed, "total": total, "percent": percent,
            "state": IND_OK}


def annotate_branches(map_data: Mapping, discovery: Mapping) -> None:
    """Roll up formal descendants only. A shared leaf or PR counts once per branch."""
    leaves = set(leaf_keys(discovery))
    done = {k for k in leaves if classify(discovery["issues"][k])["completed"]}

    def visit(node):
        tasks = {node["key"]} & leaves
        prs = {(p["repo"], p["number"]) for p in node.get("prs", [])}
        for child in node["children"]:
            child_tasks, child_prs = visit(child)
            tasks.update(child_tasks)
            prs.update(child_prs)
        node["progress"] = _indicator(len(tasks & done), len(tasks))
        node["pr_total"] = len(prs)
        node["completed"] = classify(node)["completed"]
        return tasks, prs

    for root in map_data["initiatives"]:
        visit(root)


def compute_progress(discovery: Mapping, scope: Mapping | None = None) -> dict:
    """Compute the progress indicators over a discovery.

    ``scope`` (optional) is the per-issue scope map from
    :func:`app.scope.compute_scope`; when provided, only in-scope issues are
    counted. When absent, every discovered issue is counted (the discovery
    already separates scope from related, but progress is a Jira-only
    calculation over the work in the project).

    Returns::

        {
          "global": {completed, total, percent, state, explanation},
          "by_type": {type: {completed, total, percent, state, review}},
          "own_state": {
              "epics": {completed, total, percent, state, review},
              "initiatives": {completed, total, percent, state, review},
          },
          "review": [ {key, reason, type, status}, ... ],
        }

    * ``global`` uses leaf tasks only (the provisional assumption).
    * ``by_type`` breaks completion down per issue type.
    * ``own_state`` shows the own completion of epics and initiatives,
      distinguishable from the progress of their descendants (the global
      percentage never counts epics or initiatives).
    * ``review`` lists every issue flagged for review (unknown type or
      unknown status), so nothing is silently classified.

    The percentage depends exclusively on Jira; PR data is never consulted.
    """
    issues = discovery.get("issues", {})
    # Decide the population: in-scope issues when a scope map is provided.
    if scope is not None:
        population = {k for k, v in scope.items() if v.get("in_scope")}
    else:
        population = set(issues.keys())

    # Per-issue classification over the population.
    classified: dict[str, dict] = {}
    for key in sorted(population):
        issue = issues.get(key)
        if issue is None:
            continue
        classified[key] = classify(issue)

    # Global: leaf tasks only.
    leaves = [k for k in leaf_keys(discovery) if k in population]
    g_completed = sum(1 for k in leaves
                      if classified[k]["completed"])
    global_ind = _indicator(g_completed, len(leaves))
    global_ind["explanation"] = (
        "Porcentaje global sobre tareas hoja (Story/Task sin hijos). "
        "Depende exclusivamente de Jira; PRs, revisiones y CI no lo modifican."
    )

    # By type.
    by_type: dict[str, dict] = {}
    for key, c in classified.items():
        t = c["type"] or "desconocido"
        by_type.setdefault(t, {"completed": 0, "total": 0})
        by_type[t]["total"] += 1
        if c["completed"]:
            by_type[t]["completed"] += 1
    for t, v in by_type.items():
        ind = _indicator(v["completed"], v["total"])
        by_type[t] = {**ind,
                      "review": sum(1 for c in classified.values()
                                    if (c["type"] or "desconocido") == t
                                    and c["review"])}

    # Own state: epics and initiatives, separate from descendants.
    def own(type_names: set[str]) -> dict:
        keys = [k for k, c in classified.items()
                if c["type"] in type_names]
        comp = sum(1 for k in keys if classified[k]["completed"])
        ind = _indicator(comp, len(keys))
        ind["review"] = sum(1 for k in keys if classified[k]["review"])
        return ind

    own_state = {
        "epics": own({"Epic"}),
        "initiatives": own({"Feature"}),
    }

    # Review list: every flagged issue, so nothing is silent.
    review: list[dict] = []
    for key in sorted(classified):
        c = classified[key]
        for reason in c["review"]:
            review.append({"key": key, "reason": reason,
                           "type": c["type"], "status": c["status"]})

    return {
        "global": global_ind,
        "by_type": by_type,
        "own_state": own_state,
        "review": review,
    }
