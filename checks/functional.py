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
    assert scenario == "release", f"unknown scenario {scenario}"

    h = AppHarness()
    try:
        wait_for(h.url)
        base = h.base

        # validation: mandatory + format errors reported per field
        code, body = _post(base + "/api/releases",
                           {"name": "", "branch_cut": "bad", "references": "GITHUB-1"})
        assert code == 400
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


if __name__ == "__main__":
    sys.exit(main())
