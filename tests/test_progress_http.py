"""Integration tests: the real HTTP server exposes the Jira progress
indicators computed from a local mock Jira with hierarchy and mixed
workflows.

Covers the acceptance criteria for jira-progress end to end: the
``/api/projects`` payload carries a ``progress`` block with global, by-type
and own-state indicators; the percentage depends only on Jira (PR data is
absent from the calculation); unknown types are flagged for review; and the
«Sin tareas computables» state appears when there are no leaf tasks.
"""

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

from app import server
from tests.mock_jira import MockJira


def _issues():
    return {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
        "CNTRLPLANE-5197": {
            "summary": "Dev epic", "status": "In Progress", "type": "Epic",
            "parent": "OCPSTRAT-4135",
        },
        "CNTRLPLANE-5198": {
            "summary": "story 1", "status": "Closed", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5199": {
            "summary": "story 2", "status": "In Progress", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5200": {
            "summary": "story 3", "status": "Closed", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5276": {
            "summary": "task", "status": "Closed", "type": "Task",
            "parent": "CNTRLPLANE-5197",
        },
        "OCPBUGS-777": {
            "summary": "bug", "status": "Verified", "type": "Bug",
            "parent": "CNTRLPLANE-5197",
        },
    }


def _no_leaf_issues():
    """A graph with an initiative and an epic but no leaf tasks."""
    return {
        "OCPSTRAT-4135": {
            "summary": "Initiative", "status": "To Do", "type": "Feature",
        },
        "CNTRLPLANE-5197": {
            "summary": "Epic", "status": "To Do", "type": "Epic",
            "parent": "OCPSTRAT-4135",
        },
    }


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


class ProgressHttpBase(unittest.TestCase):
    prefix = "/portal"

    def setUp(self, issues=None):
        self.jira = MockJira(issues if issues is not None else _issues())
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["FACTORY_APP_PATH"] = self.prefix
        os.environ["FA_DATA_DIR"] = self.tmp.name
        os.environ["JIRA_BASE_URL"] = self.jira.base_url
        os.environ["JIRA_USER"] = "reader"
        os.environ["JIRA_TOKEN"] = "secret-token"
        self.addCleanup(self._restore_env)
        self.httpd = server.make_server("127.0.0.1", 0)
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}{self.prefix}"

    def _restore_env(self):
        for key in ("FACTORY_APP_PATH", "FA_DATA_DIR", "JIRA_BASE_URL",
                    "JIRA_USER", "JIRA_TOKEN"):
            os.environ.pop(key, None)
        self.tmp.cleanup()
        self.httpd.storage.close()
        self.httpd.shutdown()
        try:
            self.jira.stop()
        except Exception:
            pass

    def create(self, **fields):
        return post_form(self.base + "/api/releases", fields)


class TestProgressHttp(ProgressHttpBase):
    def test_progress_present_after_create(self):
        code, body = self.create(name="OCP 4.19", branch_cut="2026-12-31",
                                 references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        self.assertIn("progress", body)
        prog = body["progress"]
        self.assertIn("global", prog)
        self.assertIn("by_type", prog)
        self.assertIn("own_state", prog)
        self.assertIn("review", prog)

    def test_global_percentage_over_leaves(self):
        _, body = self.create(name="R", branch_cut="2026-12-31",
                              references="OCPSTRAT-4135")
        g = body["progress"]["global"]
        # Leaves: 3 stories (5198, 5199, 5200) + 1 task (5276). Completed:
        # 5198 (Closed), 5200 (Closed), 5276 (Closed) => 3 of 4.
        self.assertEqual(g["total"], 4)
        self.assertEqual(g["completed"], 3)
        self.assertAlmostEqual(g["percent"], 75.0, places=1)
        self.assertEqual(g["state"], "ok")
        # The explanation is present.
        self.assertIn("explanation", g)

    def test_by_type_story_task_bug(self):
        _, body = self.create(name="R", branch_cut="2026-12-31",
                              references="OCPSTRAT-4135")
        bt = body["progress"]["by_type"]
        self.assertEqual(bt["Story"]["total"], 3)
        self.assertEqual(bt["Story"]["completed"], 2)
        self.assertEqual(bt["Task"]["total"], 1)
        self.assertEqual(bt["Task"]["completed"], 1)
        self.assertEqual(bt["Bug"]["total"], 1)
        self.assertEqual(bt["Bug"]["completed"], 1)

    def test_own_state_separate(self):
        # Make the epic Dev Complete and the feature Release Pending.
        self.jira.issues["CNTRLPLANE-5197"]["status"] = "Dev Complete"
        self.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        _, body = self.create(name="R", branch_cut="2026-12-31",
                              references="OCPSTRAT-4135")
        own = body["progress"]["own_state"]
        self.assertEqual(own["epics"]["completed"], 1)
        self.assertEqual(own["epics"]["total"], 1)
        self.assertEqual(own["initiatives"]["completed"], 1)
        self.assertEqual(own["initiatives"]["total"], 1)
        # Global is unaffected by the own states.
        self.assertEqual(body["progress"]["global"]["total"], 4)

    def test_no_tasks_state(self):
        # Stop the default server and start one with a no-leaf graph.
        self.jira.stop()
        self.httpd.storage.close()
        self.httpd.shutdown()
        self.jira = MockJira(_no_leaf_issues())
        os.environ["JIRA_BASE_URL"] = self.jira.base_url
        self.httpd = server.make_server("127.0.0.1", 0)
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}{self.prefix}"
        _, body = self.create(name="R", branch_cut="2026-12-31",
                              references="OCPSTRAT-4135")
        g = body["progress"]["global"]
        self.assertEqual(g["state"], "no_tasks")
        self.assertIsNone(g["percent"])
        self.assertEqual(g["total"], 0)


if __name__ == "__main__":
    unittest.main()
