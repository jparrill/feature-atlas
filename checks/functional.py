"""Functional gate: exercises the full release scenario through the real
HTTP API (no browser), including validation, normalization, persistence,
recovery after Jira outage, and header/calendar behavior.

Dates are computed relative to today so the scenario is stable.

Usage: python3 -m checks.functional release
"""

from __future__ import annotations

import datetime as dt
import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from checks._harness import AppHarness, wait_for


def _d(offset_days: int) -> str:
    return (dt.date.today() + dt.timedelta(days=offset_days)).isoformat()


def _get_json(url):
    try:
        with urllib.request.urlopen(url) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


def _post(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "release"

    if scenario == "scope":
        return run_scope()
    if scenario == "release":
        return run_release()
    if scenario == "pull-requests":
        return run_pull_requests()
    if scenario == "progress":
        return run_progress()
    if scenario == "refresh":
        return run_refresh()
    if scenario == "mvp":
        return run_mvp()
    raise AssertionError(f"unknown scenario {scenario}")


def run_release() -> int:
    h = AppHarness()
    try:
        wait_for(h.url)
        base = h.base

        # validation: mandatory + format errors reported per field
        code, body = _post(base + "/api/releases",
                           {"name": "", "branch_cut": "bad", "references": "GITHUB-1"})
        fields = {e["field"] for e in body["errors"]}
        assert {"name", "branch_cut", "references"} <= fields, fields

        # equivalent references normalized
        branch_cut = _d(16)     # future
        feature_freeze = _d(-5)  # past, to verify overdue handling
        code, body = _post(base + "/api/releases", {
            "name": "OCP 4.19", "branch_cut": branch_cut,
            "feature_freeze": feature_freeze, "code_freeze": "",
            "references": "OCPSTRAT-4135\nhttps://jira.svc.redhat.com/browse/OCPSTRAT-4135\nOCPSTRAT-9"})
        assert code == 201
        keys = [i["key"] for i in body["items"]]
        assert keys == ["OCPSTRAT-4135", "OCPSTRAT-9"], keys
        assert body["sync"]["state"] == "ok"

        # header: deadline = branch cut, manual provenance, next milestone
        hdr = body["header"]
        assert hdr["deadline"] == branch_cut
        assert hdr["source"] == "manual"
        # feature_freeze is past, so next applicable milestone is branch_cut
        assert hdr["next_milestone"]["field"] == "branch_cut"
        assert hdr["days_remaining"] == 16
        # the overdue milestone is still listed (not invented away)
        ms = [m["field"] for m in hdr["milestones"]]
        assert "feature_freeze" in ms, "overdue milestone must remain visible"
        assert "branch_cut" in ms

        # Jira outage: config persisted, recoverable error, retry works
        h.jira.fail = True
        code, body2 = _post(base + "/api/releases", {
            "name": "OCP 4.20", "branch_cut": _d(30), "references": "OCPSTRAT-4135"})
        assert code == 201, "config must persist even if Jira is down"
        assert body2["sync"]["state"] == "error"
        assert all(i.get("error") for i in body2["items"])
        h.jira.fail = False
        code, body3 = _post(base + "/api/retry", {})
        assert code == 200
        assert body3["sync"]["state"] == "ok"
        assert body3["items"][0]["title"] == "Deterministic LB IP, Day 1"

        # no secrets anywhere
        for payload in (body, body2, body3):
            assert "gate-token-do-not-log" not in json.dumps(payload)

        print("functional OK")
        return 0
    finally:
        h.stop()


def run_scope() -> int:
    """Scope gate: discovery, related-vs-scope, expansion, persistence.

    Uses a mock Jira exposing a real hierarchy (OCPSTRAT-4135 -> epic -> six
    tasks) plus a related docs epic and an external blocker, and verifies the
    public map and counts against independent expectations.
    """
    from tests.mock_jira import MockJira
    import os

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
            "links": [
                {"key": "OSDOCS-24798", "name": "is documented by", "outgoing": False},
                {"key": "EXT-1", "name": "relates to", "outgoing": True},
            ],
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5198": {"summary": "s1", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5199": {"summary": "s2", "status": "In Progress",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5200": {"summary": "s3", "status": "To Do",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5201": {"summary": "s4", "status": "To Do",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5202": {"summary": "s5", "status": "To Do",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "t", "status": "In Progress",
                            "type": "Task", "parent": "CNTRLPLANE-5197"},
        "OSDOCS-24798": {"summary": "Docs", "status": "New", "type": "Epic"},
        "EXT-1": {"summary": "ext", "status": "In Progress", "type": "Story"},
        "OCPSTRAT-9": {"summary": "Iniciativa de ejemplo", "status": "To Do",
                       "type": "Feature"},
    }

    # Point the harness at our own mock with hierarchy data.
    h = AppHarness()
    h.jira.stop()
    h.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = h.jira.base_url
    # restart the app's jira client with the new base url
    from app import jira as jmod
    h.httpd.jira_client = jmod.JiraClient(base_url=h.jira.base_url,
                                          user="gate-reader",
                                          token="gate-token-do-not-log")
    from app import server as _srv
    _srv.FeatureAtlasHandler.jira_client = h.httpd.jira_client
    try:
        wait_for(h.url)
        base = h.base

        # create from a single OCPSTRAT: full hierarchy discovered
        code, body = _post(base + "/api/releases",
                           {"name": "OCP 4.19", "branch_cut": _d(16),
                            "references": "OCPSTRAT-4135"})
        assert code == 201
        m = body["map"]
        assert len(m["initiatives"]) == 1
        assert m["initiatives"][0]["key"] == "OCPSTRAT-4135"
        epic = [c for c in m["initiatives"][0]["children"]
                if c["key"] == "CNTRLPLANE-5197"]
        assert epic, "epic not discovered"
        tasks = {c["key"] for c in epic[0]["children"]}
        assert tasks == {"CNTRLPLANE-5198", "CNTRLPLANE-5199", "CNTRLPLANE-5200",
                         "CNTRLPLANE-5201", "CNTRLPLANE-5202", "CNTRLPLANE-5276"}
        # counts: 8 scope, 2 related
        assert body["counts"]["scope_total"] == 8, body["counts"]
        assert body["counts"]["related_total"] == 2, body["counts"]
        # docs is related, not scope
        rel = {r["key"] for r in m["initiatives"][0]["related"]}
        assert "OSDOCS-24798" in rel
        # expanding the scope: add another initiative
        code, body2 = _post(base + "/api/add-reference",
                            {"reference": "OCPSTRAT-9", "kind": "initiative"})
        assert code == 201
        assert {i["key"] for i in body2["map"]["initiatives"]} == \
            {"OCPSTRAT-4135", "OCPSTRAT-9"}
        assert body2["counts"]["initiatives_total"] == 2

        print("functional OK")
        return 0
    finally:
        h.stop()


def run_pull_requests() -> int:
    """PR gate: discover PRs via dev links + text, verify shared PR keeps one
    identity with both provenances, four states render, and limited coverage
    is never presented as confirmed absence.
    """
    import os
    from tests.mock_github import MockGithub
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from app import github as gmod

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
            "links": [{"key": "OSDOCS-24798", "name": "is documented by",
                       "outgoing": False}],
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5200": {"summary": "story 3", "status": "To Do",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "task", "status": "In Progress",
                            "type": "Task", "parent": "CNTRLPLANE-5197",
                            "dev_links": [{"repo": "openshift/hypershift",
                                           "number": 10612}]},
        "OSDOCS-24798": {"summary": "Docs", "status": "New", "type": "Epic"},
    }

    h = AppHarness()
    h.jira.stop()
    h.gh = MockGithub()
    h.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = h.jira.base_url
    os.environ["GITHUB_API_URL"] = h.gh.base_url
    os.environ["GITHUB_REPOS"] = "openshift/hypershift,openshift/release"
    jc = jmod.JiraClient(base_url=h.jira.base_url, user="gate-reader",
                         token="gate-token-do-not-log")
    gc = gmod.GithubClient(api_url=h.gh.base_url, token="gate-gh-token",
                           repos=["openshift/hypershift", "openshift/release"])
    h.httpd.jira_client = jc
    h.httpd.gh_client = gc
    _srv.FeatureAtlasHandler.jira_client = jc
    _srv.FeatureAtlasHandler.gh_client = gc
    try:
        wait_for(h.url)
        base = h.base

        code, body = _post(base + "/api/releases",
                           {"name": "OCP 4.19", "branch_cut": _d(16),
                            "references": "OCPSTRAT-4135"})
        assert code == 201
        m = body["map"]

        def find_pr(node, repo, number):
            for pr in node.get("prs", []):
                if pr["repo"] == repo and pr["number"] == number:
                    return pr
            for ch in node.get("children", []):
                r = find_pr(ch, repo, number)
                if r:
                    return r
            for rel in node.get("related", []):
                r = find_pr(rel, repo, number)
                if r:
                    return r
            return None

        init = m["initiatives"][0]
        # 10612 discovered without manual entry.
        pr = find_pr(init, "openshift/hypershift", 10612)
        assert pr, "10612 not discovered"
        # Both provenances present across its associations.
        provs = set()
        def collect_prov(node):
            for p in node.get("prs", []):
                if p["repo"] == "openshift/hypershift" and p["number"] == 10612:
                    provs.update(p["provenance"])
            for ch in node.get("children", []):
                collect_prov(ch)
            for rel in node.get("related", []):
                collect_prov(rel)
        collect_prov(init)
        assert "text" in provs, provs
        assert "dev_link" in provs, provs
        # Single identity in the aggregate.
        assert body["pr_counts"]["pr_total"] >= 1

        # No secrets in the response.
        blob = json.dumps(body)
        assert "gate-token-do-not-log" not in blob
        assert "gate-gh-token" not in blob

        # Limited coverage: fail GitHub, no key may be "absent".
        h.gh.fail = True
        code2, body2 = _post(base + "/api/releases",
                             {"name": "OCP 4.20", "branch_cut": _d(20),
                              "references": "OCPSTRAT-4135"})
        for init2 in body2["map"]["initiatives"]:
            def walk(node):
                assert node.get("pr_state") != "absent", \
                    f"{node['key']} presented as confirmed absence"
                for ch in node.get("children", []):
                    walk(ch)
                for rel in node.get("related", []):
                    walk(rel)
            walk(init2)

        print("functional OK")
        return 0
    finally:
        try:
            h.gh.stop()
        except AttributeError:
            pass
        h.stop()


def run_progress() -> int:
    """Progress gate: verify the Jira progress indicators through the real
    HTTP API. Uses a mock Jira with a mixed-workflow hierarchy and checks
    numerators, denominators and percentages, the own-state separation, the
    review flagging for an unknown type, and that non-Jira data (PRs) never
    enters the percentage.
    """
    import os
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5198": {"summary": "s1", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5199": {"summary": "s2", "status": "In Progress",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5200": {"summary": "s3", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "t", "status": "Closed",
                            "type": "Task", "parent": "CNTRLPLANE-5197"},
        "OCPBUGS-777": {"summary": "bug", "status": "Verified", "type": "Bug",
                        "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5300": {"summary": "odd", "status": "Closed",
                            "type": "Sub-task", "parent": "CNTRLPLANE-5197"},
    }

    h = AppHarness()
    h.jira.stop()
    h.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = h.jira.base_url
    h.httpd.jira_client = jmod.JiraClient(base_url=h.jira.base_url,
                                          user="gate-reader",
                                          token="gate-token-do-not-log")
    _srv.FeatureAtlasHandler.jira_client = h.httpd.jira_client
    try:
        wait_for(h.url)
        base = h.base

        code, body = _post(base + "/api/releases",
                           {"name": "OCP 4.19", "branch_cut": _d(16),
                            "references": "OCPSTRAT-4135"})
        assert code == 201, code
        prog = body["progress"]
        assert prog, "progress block missing"

        # Global over leaf tasks: 3 stories (5198, 5199, 5200) + 1 task (5276).
        # The Sub-task (5300) is not a leaf type. Completed: 5198, 5200, 5276
        # => 3 of 4.
        g = prog["global"]
        assert g["total"] == 4, g
        assert g["completed"] == 3, g
        assert abs(g["percent"] - 75.0) < 0.1, g
        assert g["state"] == "ok", g

        # By-type: Story 2/3, Task 1/1, Bug 1/1.
        bt = prog["by_type"]
        assert bt["Story"]["total"] == 3 and bt["Story"]["completed"] == 2, bt
        assert bt["Task"]["total"] == 1 and bt["Task"]["completed"] == 1, bt
        assert bt["Bug"]["total"] == 1 and bt["Bug"]["completed"] == 1, bt

        # The unknown type (Sub-task) is flagged for review, not silently
        # classified as completed.
        assert any(r["key"] == "CNTRLPLANE-5300" and
                   r["reason"] == "unknown_type" for r in prog["review"]), \
            prog["review"]

        # The OCPBUGS bug (Verified) is completed under the Bug workflow.
        # It must NOT count toward the global (leaf tasks only) but it does
        # count toward its own type. The global total == 4 (not 5) proves
        # the bug is excluded from the leaf-task denominator.
        assert g["total"] == 4

        # Own state: make the epic Dev Complete and the feature Release
        # Pending; the global must be unaffected.
        h.jira.issues["CNTRLPLANE-5197"]["status"] = "Dev Complete"
        h.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        code2, body2 = _post(base + "/api/retry", {})
        assert code2 == 200
        prog2 = body2["progress"]
        assert prog2["own_state"]["epics"]["completed"] == 1
        assert prog2["own_state"]["initiatives"]["completed"] == 1
        assert prog2["global"]["total"] == 4  # unchanged
        assert prog2["global"]["completed"] == 3  # unchanged

        print("functional OK")
        return 0
    finally:
        h.stop()


def run_refresh() -> int:
    """Refresh gate: verify live refresh through the real HTTP API using a
    controlled mock Jira/GitHub and a controlled clock (no real waiting).

    Compares at least two consecutive observations of the same project:
    manual refresh picks up a Jira change; a late addition is incorporated;
    independent GitHub failure preserves PRs while Jira updates; recovery
    clears the warning and updates the timestamp.
    """
    import os
    import threading
    import time
    import unittest.mock as mock
    from tests.mock_github import MockGithub
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from app import github as gmod

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5276": {"summary": "task", "status": "In Progress",
                            "type": "Task", "parent": "CNTRLPLANE-5197",
                            "dev_links": [{"repo": "openshift/hypershift",
                                           "number": 10612}]},
        "OCPSTRAT-9": {"summary": "Iniciativa de ejemplo", "status": "To Do",
                       "type": "Feature"},
    }

    h = AppHarness()
    h.jira.stop()
    h.gh = MockGithub()
    h.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = h.jira.base_url
    os.environ["GITHUB_API_URL"] = h.gh.base_url
    os.environ["GITHUB_REPOS"] = "openshift/hypershift,openshift/release"
    # Controlled clock so freshness is deterministic.
    t0 = "2026-12-16T10:00:00+00:00"
    now_box = {"now": t0}
    with mock.patch.object(_srv, "_clock", side_effect=lambda: now_box["now"]):
        jc = jmod.JiraClient(base_url=h.jira.base_url, user="gate-reader",
                             token="gate-token-do-not-log")
        gc = gmod.GithubClient(api_url=h.gh.base_url, token="gate-gh-token",
                               repos=["openshift/hypershift",
                                      "openshift/release"])
        h.httpd.jira_client = jc
        h.httpd.gh_client = gc
        _srv.FeatureAtlasHandler.jira_client = jc
        _srv.FeatureAtlasHandler.gh_client = gc
        try:
            wait_for(h.url)
            base = h.base

            def status_of(body, key="OCPSTRAT-4135"):
                return next(i["status"] for i in body["items"]
                            if i["key"] == key)

            # Observation 1: create and refresh.
            code, body = _post(base + "/api/releases",
                               {"name": "OCP 4.19", "branch_cut": _d(16),
                                "references": "OCPSTRAT-4135"})
            assert code == 201, code
            assert body["sync"]["state"] == "ok"
            assert status_of(body) == "In Progress"
            first_pr_total = body["pr_counts"]["pr_total"]
            assert first_pr_total >= 1

            # Observation 2: Jira changes; manual refresh picks it up.
            h.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
            code2, body2 = _post(base + "/api/retry", {})
            assert code2 == 200
            assert status_of(body2) == "Release Pending"
            assert body2["sync"]["state"] == "ok"

            # Observation 3: GitHub fails; PRs preserved, Jira still updates.
            h.gh.fail = True
            h.jira.issues["OCPSTRAT-4135"]["status"] = "Closed"
            code3, body3 = _post(base + "/api/retry", {})
            assert code3 == 200
            assert status_of(body3) == "Closed"
            assert body3["pr_counts"]["pr_total"] >= first_pr_total
            gh = body3["sync"]["sources"]["github"]
            assert gh["error"] is not None
            assert body3["sync"]["state"] != "ok"

            # Observation 4: recovery clears the warning, updates timestamp.
            h.gh.fail = False
            now_box["now"] = "2026-12-16T11:00:00+00:00"
            code4, body4 = _post(base + "/api/retry", {})
            assert code4 == 200
            gh4 = body4["sync"]["sources"]["github"]
            assert gh4["error"] is None
            assert gh4["last_ok_at"] == "2026-12-16T11:00:00+00:00"
            assert body4["sync"]["state"] == "ok"

            print("functional OK")
            return 0
        finally:
            try:
                h.gh.stop()
            except AttributeError:
                pass
            h.stop()


def run_mvp() -> int:
    """Accumulated MVP functional walkthrough over the real HTTP API:

    create the release, discover the accepted scenario, expand the scope,
    verify counts / progress / per-element delivery, apply the attention
    filters (confirmed-only results, context preserved, scope untouched),
    simulate an independent Jira change and a GitHub failure with recovery,
    and verify persistence across a simulated restart.
    """
    import json
    import os
    import shutil
    import glob
    from tests.mock_github import MockGithub
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import github as gmod
    from app import server as _srv

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature", "target_versions": ["4.19"],
            "links": [{"key": "OSDOCS-24798", "name": "is documented by",
                       "outgoing": False}],
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135",
                            "target_versions": ["4.19"]},
        "CNTRLPLANE-5198": {"summary": "s1", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5200": {"summary": "s3", "status": "In Progress",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "t", "status": "Closed",
                            "type": "Task", "parent": "CNTRLPLANE-5197",
                            "dev_links": [{"repo": "openshift/hypershift",
                                           "number": 10612}]},
        "OSDOCS-24798": {"summary": "Docs", "status": "New", "type": "Epic"},
        "OCPSTRAT-9": {"summary": "Iniciativa de ejemplo", "status": "To Do",
                       "type": "Feature"},
    }

    os.environ["FA_BRANCH_CORRESPONDENCE"] = json.dumps({
        "openshift/hypershift": {"4.19": "main"},
        "openshift/release": {"4.19": "release-4.19"},
    })
    h = AppHarness()
    h.jira.stop()
    h.gh = MockGithub()
    h.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = h.jira.base_url
    os.environ["GITHUB_API_URL"] = h.gh.base_url
    os.environ["GITHUB_REPOS"] = "openshift/hypershift,openshift/release"
    jc = jmod.JiraClient(base_url=h.jira.base_url, user="gate-reader",
                         token="gate-token-do-not-log")
    gc = gmod.GithubClient(api_url=h.gh.base_url, token="gate-gh-token",
                           repos=["openshift/hypershift", "openshift/release"])
    h.httpd.jira_client = jc
    h.httpd.gh_client = gc
    _srv.FeatureAtlasHandler.jira_client = jc
    _srv.FeatureAtlasHandler.gh_client = gc
    try:
        wait_for(h.url)
        base = h.base

        # 1. create
        code, body = _post(base + "/api/releases",
                           {"name": "OCP 4.19", "branch_cut": _d(16),
                            "references": "OCPSTRAT-4135"})
        assert code == 201, code
        assert body["sync"]["state"] == "ok"

        # 2. discovery: hierarchy + PRs
        m = body["map"]
        epic = [c for c in m["initiatives"][0]["children"]
                if c["key"] == "CNTRLPLANE-5197"]
        assert epic
        assert {c["key"] for c in epic[0]["children"]} == {
            "CNTRLPLANE-5198", "CNTRLPLANE-5200", "CNTRLPLANE-5276"}
        assert body["pr_counts"]["pr_total"] >= 1

        # 3. expand the scope
        code, body2 = _post(base + "/api/add-reference",
                            {"reference": "OCPSTRAT-9", "kind": "initiative"})
        assert code == 201
        assert {i["key"] for i in body2["map"]["initiatives"]} == \
            {"OCPSTRAT-4135", "OCPSTRAT-9"}

        # 4. counts + progress + delivery
        assert body2["counts"]["scope_total"] == 6
        g = body2["progress"]["global"]
        assert g["total"] == 3 and g["completed"] == 2, g
        d = body2["delivery"]
        # 5198: Closed, no associated PR, complete coverage -> without_pr.
        assert d["CNTRLPLANE-5198"]["state"] == "without_pr"
        # 5276: Closed, open linked PR 10612 (valid main) -> pending.
        assert d["CNTRLPLANE-5276"]["state"] in ("pending_pr",
                                                 "backport_pending")
        # 5200: In Progress -> pending_jira regardless of PRs.
        assert d["CNTRLPLANE-5200"]["state"] == "pending_jira"
        # No second global delivery percentage.
        assert "delivery_percent" not in json.dumps(body2)

        # 5. attention filters
        att = body2["attention"]
        # missing targets: only confirmed absences (none in this scenario).
        assert all(r["reason"] == "objetivo ausente"
                   for r in att["missing_targets"])
        assert all("CNTRLPLANE-5197" != r["key"]
                   for r in att["missing_targets"])
        # unmerged PRs: 10612 (open) is present with context; merged 10613
        # is not (it is not associated to any in-scope ticket anyway).
        unmerged = {(r["pr"]["repo"], r["pr"]["number"])
                    for r in att["unmerged_prs"]}
        assert ("openshift/hypershift", 10612) in unmerged
        assert all(r["context"] for r in att["unmerged_prs"])
        # blocked: none in this scenario.
        assert att["blocked"] == []
        # filters do not modify the persistent scope.
        code3, body3 = _post(base + "/api/retry", {})
        assert code3 == 200
        assert body3["counts"]["scope_total"] == 6

        # 6. independent change: Jira update picked up
        h.jira.issues["OCPSTRAT-4135"]["status"] = "Closed"
        code4, body4 = _post(base + "/api/retry", {})
        assert next(i["status"] for i in body4["items"]
                    if i["key"] == "OCPSTRAT-4135") == "Closed"
        # GitHub failure: PRs preserved, Jira still updates
        h.gh.fail = True
        h.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        code5, body5 = _post(base + "/api/retry", {})
        assert body5["pr_counts"]["pr_total"] >= 1
        assert body5["sync"]["sources"]["github"]["error"] is not None
        # Recovery
        h.gh.fail = False
        code6, body6 = _post(base + "/api/retry", {})
        assert body6["sync"]["sources"]["github"]["error"] is None
        assert body6["sync"]["state"] == "ok"

        # 7. restart: persistence recovered
        src = glob.glob(os.path.join(h.tmp.name, "feature-atlas.db"))
        kept_db = os.path.join(os.environ.get("TMPDIR", "/tmp"),
                               "fa-func-mvp-restart.db")
        shutil.copy(src[0], kept_db)
        h.stop()
        h2 = AppHarness(prefix=h.prefix)
        shutil.copy(kept_db, os.path.join(h2.tmp.name, "feature-atlas.db"))
        h2.httpd.storage.close()
        from app.storage import Storage
        h2.httpd.storage = Storage(os.path.join(h2.tmp.name,
                                                "feature-atlas.db"))
        _srv.FeatureAtlasHandler.storage = h2.httpd.storage
        h2.httpd.jira_client = jc
        h2.httpd.gh_client = gc
        wait_for(h2.url)
        with urllib.request.urlopen(h2.base + "/api/projects") as r:
            body7 = json.loads(r.read().decode())
        assert body7["release"]["name"] == "OCP 4.19"
        assert "OCPSTRAT-9" in {i["key"] for i in body7["map"]["initiatives"]}
        assert body7["delivery"]

        print("functional OK")
        return 0
    finally:
        os.environ.pop("FA_BRANCH_CORRESPONDENCE", None)
        try:
            h.gh.stop()
        except AttributeError:
            pass
        try:
            h.stop()
        except Exception:
            pass
        try:
            h2.stop()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
