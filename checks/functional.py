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


if __name__ == "__main__":
    sys.exit(main())
