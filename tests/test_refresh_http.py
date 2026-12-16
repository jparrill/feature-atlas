"""Integration tests: the real HTTP server + refresh coordinator with a
controlled clock and local mock Jira/GitHub.

Covers the observable refresh behaviour through the public API: startup
enqueue, open-stale background refresh, manual refresh coalescing, late
addition, independent source failures, recovery, and persistence across a
restart.
"""

import json
import os
import tempfile
import threading
import time
import unittest
import urllib.error
import urllib.parse
import urllib.request
import unittest.mock as mock

from app import jira, server
from tests.mock_github import MockGithub
from tests.mock_jira import MockJira


def post_form(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type":
                                          "application/x-www-form-urlencoded"})
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


def get_json(url):
    try:
        with urllib.request.urlopen(url) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as exc:
        return exc.code, json.loads(exc.read().decode())


class RefreshHttpBase(unittest.TestCase):
    prefix = "/portal"

    def setUp(self):
        self.jira = MockJira()
        self.gh = MockGithub()
        self.tmp = tempfile.TemporaryDirectory()
        self.saved = {}
        for key, val in (
            ("FACTORY_APP_PATH", self.prefix),
            ("FA_DATA_DIR", self.tmp.name),
            ("JIRA_BASE_URL", self.jira.base_url),
            ("JIRA_USER", "reader"),
            ("JIRA_TOKEN", "secret-token"),
            ("GITHUB_API_URL", self.gh.base_url),
            ("GITHUB_REPOS", "openshift/hypershift,openshift/release"),
            ("FA_REFRESH_CADENCE", "3600"),
            ("FA_FRESH_WINDOW", "3600"),
        ):
            self.saved[key] = os.environ.get(key)
            os.environ[key] = val
        self.addCleanup(self._restore)
        # Controlled clock.
        self.t0 = "2026-12-16T10:00:00+00:00"
        self._now = self.t0
        self._patcher = mock.patch.object(server, "_clock",
                                          side_effect=lambda: self._now)
        self._patcher.start()
        self.addCleanup(self._patcher.stop)
        # Start the server WITHOUT the automatic scheduler so the controlled
        # clock is the only thing driving refreshes; we trigger refreshes via
        # the API (open-stale, manual) and the coordinator directly.
        self.httpd = server.make_server("127.0.0.1", 0,
                                        start_scheduler=False)
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}{self.prefix}"

    def _restore(self):
        for key, val in self.saved.items():
            if val is None:
                os.environ.pop(key, None)
            else:
                os.environ[key] = val
        self.httpd.shutdown()
        self.httpd.storage.close()
        self.tmp.cleanup()
        self.jira.stop()
        self.gh.stop()

    def set_now(self, iso):
        self._now = iso

    def create(self, **fields):
        return post_form(self.base + "/api/releases", fields)


class TestOpenStale(RefreshHttpBase):
    def test_open_stale_serves_last_valid_and_refreshes_background(self):
        code, body = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                 references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        self.assertEqual(body["sync"]["state"], "ok")
        # Change the source: a new child appears.
        self.jira.issues["CNTRLPLANE-5197"] = {
            "summary": "Dev epic", "status": "In Progress",
            "type": "Epic", "parent": "OCPSTRAT-4135"}
        # Age the project beyond the freshness window.
        self.set_now("2026-12-16T14:00:00+00:00")
        # Open the project: it must immediately serve the last valid map
        # (which does NOT yet have the new epic) and start a background
        # refresh.
        gate = threading.Event()
        fetch = jira.JiraClient.fetch_full
        def slow(client, key):
            gate.wait(3)
            return fetch(client, key)
        with mock.patch.object(jira.JiraClient, "fetch_full", slow):
            start = time.monotonic()
            code, proj = get_json(self.base + "/api/projects")
            gate.set()
            self.assertLess(time.monotonic() - start, 2)
        self.assertNotIn("CNTRLPLANE-5197", json.dumps(proj["map"]))
        self.assertEqual(code, 200)
        # The background refresh is async; poll until the new epic appears.
        deadline = time.time() + 5
        seen_new = False
        while time.time() < deadline:
            _, proj = get_json(self.base + "/api/projects?cached=1")
            text = json.dumps(proj)
            if "CNTRLPLANE-5197" in text and proj["sync"]["state"] == "ok":
                seen_new = True
                break
            time.sleep(0.1)
        self.assertTrue(seen_new, "background refresh did not pick up change")
        # Freshness recovered.
        self.assertEqual(proj["sync"]["state"], "ok")

    def test_first_open_without_data_shows_syncing(self):
        # Create with Jira down: no data, recoverable error.
        self.jira.fail = True
        code, body = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                 references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        self.assertEqual(body["sync"]["state"], "error")
        # Open: shows the error/recoverable state, not a definitive empty map.
        code, proj = get_json(self.base + "/api/projects")
        self.assertEqual(code, 200)
        self.assertIn(proj["sync"]["state"], ("error", "syncing"))


class TestManualRefresh(RefreshHttpBase):
    def test_activity_tracks_real_work_without_triggering_another_pass(self):
        self.assertEqual(get_json(self.base + "/api/activity"), (200, {}))
        entered, resume = threading.Event(), threading.Event()
        original = server.github.GithubClient.search_prs

        def paused(client, key):
            entered.set()
            resume.wait(timeout=5)
            return original(client, key)

        with mock.patch.object(server.github.GithubClient, "search_prs", paused):
            worker = threading.Thread(target=self.create, kwargs={
                "name": "OCP 4.19", "branch_cut": "2026-12-31", "references": "OCPSTRAT-4135"})
            worker.start()
            try:
                self.assertTrue(entered.wait(timeout=5))
                code, steps = get_json(self.base + "/api/activity")
                self.assertEqual(code, 200)
                self.assertEqual(steps["jira"]["state"], "done")
                self.assertEqual(steps["github"]["state"], "running")
                self.assertGreaterEqual(steps["github"]["total"], 1)
                self.assertEqual(steps["map"]["state"], "pending")
                self.assertNotIn("secret-token", json.dumps(steps))
            finally:
                resume.set()
                worker.join(timeout=10)
        self.assertFalse(worker.is_alive())
        self.assertEqual({s["state"] for s in get_json(self.base + "/api/activity")[1].values()}, {"done"})
        self.jira.fail = True
        post_form(self.base + "/api/retry", {})
        steps = get_json(self.base + "/api/activity")[1]
        self.assertEqual(steps["jira"]["state"], "partial")
        self.assertEqual(steps["github"]["state"], "done")

    def test_manual_refresh_updates_view(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        # Change status in Jira.
        self.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        code, body = post_form(self.base + "/api/retry", {})
        self.assertEqual(code, 200)
        item = body["items"][0]
        self.assertEqual(item["status"], "Release Pending")
        self.assertEqual(body["sync"]["state"], "ok")

    def test_concurrent_manual_refresh_no_duplicate(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        coord = self.httpd.coordinator
        active = []
        peak = [0]
        lock = threading.Lock()
        real_run = server.run_refresh

        def slow_run(storage, jc, rid_, gc=None, **kwargs):
            with lock:
                active.append(1)
                peak[0] = max(peak[0], len(active))
            time.sleep(0.3)
            with lock:
                active.pop()
            return real_run(storage, jc, rid_, gc, **kwargs)

        with mock.patch.object(server, "run_refresh", side_effect=slow_run):
            rid = self.httpd.storage.latest_release()["id"]
            jc = server.FeatureAtlasHandler.jira_client
            gc = server.FeatureAtlasHandler.gh_client
            t = threading.Thread(
                target=lambda: coord.request_refresh(rid, jc, gc))
            t.start()
            time.sleep(0.1)  # first run active
            r2 = coord.request_refresh(rid, jc, gc)
            self.assertIsNone(r2)
            t.join()
        self.assertEqual(peak[0], 1)


class TestLateAddition(RefreshHttpBase):
    def test_add_reference_during_run_is_incorporated(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        coord = self.httpd.coordinator
        rid = self.httpd.storage.latest_release()["id"]
        started = threading.Event()
        gate = threading.Event()
        real_run = server.run_refresh

        def blocking_run(storage, jc, rid_, gc=None, **kwargs):
            started.set()
            gate.wait(timeout=3)
            return real_run(storage, jc, rid_, gc, **kwargs)

        jc = server.FeatureAtlasHandler.jira_client
        gc = server.FeatureAtlasHandler.gh_client
        with mock.patch.object(server, "run_refresh", side_effect=blocking_run):
            t = threading.Thread(
                target=lambda: coord.request_refresh(rid, jc, gc))
            t.start()
            self.assertTrue(started.wait(timeout=2))
            # Add a reference via the public API while the run is active.
            code, body = post_form(self.base + "/api/add-reference",
                                   {"reference": "OCPSTRAT-9",
                                    "kind": "initiative"})
            self.assertEqual(code, 201)
            gate.set()
            t.join()
        # The addition must be present after the run (follow-up pass).
        _, proj = get_json(self.base + "/api/projects")
        self.assertIn("OCPSTRAT-9", json.dumps(proj))


class TestIndependentFailures(RefreshHttpBase):
    def test_unreadable_root_does_not_freeze_other_branches(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135\nOCPSTRAT-88888")
        self.jira.issues["DEV-42"] = {"summary": "New story", "type": "Story",
                                     "status": "Closed", "parent": "OCPSTRAT-4135"}
        _, after = post_form(self.base + "/api/retry", {})
        self.assertTrue(after["sync"]["sources"]["jira"]["error"])
        root = next(r for r in after["map"]["initiatives"] if r["key"] == "OCPSTRAT-4135")
        self.assertIn("DEV-42", [c["key"] for c in root["children"]])
        self.assertEqual(root["progress"]["completed"], 1)

    def test_github_down_keeps_prs_jira_updates(self):
        code, body = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                 references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        # PRs discovered.
        first_pr_total = body["pr_counts"]["pr_total"]
        self.assertGreaterEqual(first_pr_total, 1)
        # GitHub goes down.
        self.gh.fail = True
        # Jira changes.
        self.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        code, body2 = post_form(self.base + "/api/retry", {})
        self.assertEqual(code, 200)
        # Jira updated.
        self.assertEqual(body2["items"][0]["status"], "Release Pending")
        # PRs preserved (not wiped), source marked error/stale.
        self.assertGreaterEqual(body2["pr_counts"]["pr_total"], first_pr_total)
        gh = body2["sync"]["sources"]["github"]
        self.assertIsNotNone(gh["error"])
        # Global state not ok.
        self.assertNotEqual(body2["sync"]["state"], "ok")

    def test_partial_children_preserve_graph_until_confirmed_removal(self):
        self.jira.issues["DEV-42"] = {"summary": "Epic", "type": "Epic",
                                     "status": "Open", "parent": "OCPSTRAT-4135"}
        _, before = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                references="OCPSTRAT-4135")
        self.assertIn("DEV-42", json.dumps(before["map"]))
        del self.jira.issues["DEV-42"]
        with mock.patch.object(jira.JiraClient, "list_children", side_effect=TimeoutError):
            _, partial = post_form(self.base + "/api/retry", {})
        self.assertIn("DEV-42", json.dumps(partial["map"]))
        self.assertTrue(partial["sync"]["sources"]["jira"]["error"])
        _, after = post_form(self.base + "/api/retry", {})
        self.assertNotIn("DEV-42", json.dumps(after["map"]))

    def test_jira_down_keeps_hierarchy_github_updates(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        self.gh.prs["openshift/hypershift"][0]["title"] = "OCPSTRAT-4135 new PR"
        # Jira goes down.
        self.jira.fail = True
        code, body = post_form(self.base + "/api/retry", {})
        self.assertEqual(code, 200)
        self.assertIn("10612", json.dumps(body["map"]))
        # Previous hierarchy preserved (OCPSTRAT-4135 still present).
        self.assertIn("OCPSTRAT-4135", json.dumps(body))
        jira_src = body["sync"]["sources"]["jira"]
        self.assertIsNotNone(jira_src["error"])
        self.assertNotEqual(body["sync"]["state"], "ok")

    def test_both_down_with_prior_data_keeps_map(self):
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        self.jira.fail = True
        self.gh.fail = True
        code, body = post_form(self.base + "/api/retry", {})
        self.assertEqual(code, 200)
        # Map preserved from the prior good state.
        self.assertIn("OCPSTRAT-4135", json.dumps(body))
        self.assertNotEqual(body["sync"]["state"], "ok")


class TestRecovery(RefreshHttpBase):
    def test_recovery_updates_timestamp_and_clears_warning(self):
        self.jira.fail = True
        self.create(name="OCP 4.19", branch_cut="2026-12-31",
                    references="OCPSTRAT-4135")
        self.jira.fail = False
        self.set_now("2026-12-16T11:00:00+00:00")
        code, body = post_form(self.base + "/api/retry", {})
        self.assertEqual(code, 200)
        jira_src = body["sync"]["sources"]["jira"]
        self.assertIsNone(jira_src["error"])
        self.assertEqual(jira_src["last_ok_at"], "2026-12-16T11:00:00+00:00")
        self.assertEqual(body["sync"]["state"], "ok")


class TestRestart(RefreshHttpBase):
    def test_source_states_persist_across_restart(self):
        code, body = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                 references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        # Restart: new server, same storage dir.
        self.httpd.shutdown()
        self.httpd.storage.close()
        httpd2 = server.make_server("127.0.0.1", 0, start_scheduler=False)
        t2 = threading.Thread(target=httpd2.serve_forever, daemon=True)
        t2.start()
        try:
            base2 = f"http://127.0.0.1:{httpd2.server_address[1]}{self.prefix}"
            # The persisted source states mean the project is still fresh;
            # opening it should NOT trigger a redundant refresh.
            code, proj = get_json(base2 + "/api/projects")
            self.assertEqual(code, 200)
            self.assertEqual(proj["sync"]["state"], "ok")
            self.assertIn("OCPSTRAT-4135", json.dumps(proj))
        finally:
            httpd2.shutdown()
            httpd2.storage.close()


if __name__ == "__main__":
    unittest.main()
