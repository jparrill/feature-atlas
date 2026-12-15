"""Deploy gate: the real application boots under a non-empty prefix, serves
the page and a useful, non-sensitive status; a created release persists to
the mounted storage path.

Usage: python3 -m checks.deploy
"""

from __future__ import annotations

import json
import sys
import urllib.error
import urllib.parse
import urllib.request

from checks._harness import AppHarness, wait_for


def _get_json(url):
    with urllib.request.urlopen(url) as resp:
        return json.loads(resp.read().decode())


def _post(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return json.loads(exc.read().decode())


def main() -> int:
    harness = AppHarness()
    try:
        wait_for(harness.url)

        status = _get_json(harness.base + "/api/status")
        assert status["status"] == "ok", "status not ok"
        assert status["app_path"] == harness.prefix, "prefix mismatch"
        assert status["jira_configured"] is True, "jira not configured"
        blob = json.dumps(status)
        assert "gate-token-do-not-log" not in blob, "secret leaked in status"

        page = urllib.request.urlopen(harness.url).read().decode()
        assert 'id="new-project"' in page
        assert 'id="project-form-title"' in page
        assert "Nueva release" in page

        created = _post(harness.base + "/api/releases", {
            "name": "OCP 4.19",
            "branch_cut": "2026-12-31",
            "feature_freeze": "",
            "code_freeze": "",
            "references": "OCPSTRAT-4135",
        })
        assert created["release"]["name"] == "OCP 4.19"
        assert created["sync"]["state"] == "ok"
        assert created["items"][0]["key"] == "OCPSTRAT-4135"

        # persistence: same storage dir is where the data landed
        import glob
        dbs = glob.glob(harness.tmp.name + "/*.db")
        assert dbs, "no database written to FA_DATA_DIR"

        print("deploy OK")
        return 0
    finally:
        harness.stop()


if __name__ == "__main__":
    sys.exit(main())
