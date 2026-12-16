"""Integration tests: the real HTTP server + Jira client against a local
mock Jira that exposes hierarchy, links and release targets.

Covers the scope-discovery flow end to end: create a release from a single
OCPSTRAT, verify the discovered map and counts, expand the scope by adding an
initiative/epic/bug/related ticket, and verify manual additions persist
across a restart.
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
            "links": [
                {"key": "OSDOCS-24798", "name": "is documented by", "outgoing": False},
                {"key": "EXT-1", "name": "relates to", "outgoing": True},
            ],
            "target_versions": ["OCP 4.19"],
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
            "summary": "story 3", "status": "To Do", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5201": {
            "summary": "story 4", "status": "To Do", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5202": {
            "summary": "story 5", "status": "To Do", "type": "Story",
            "parent": "CNTRLPLANE-5197",
        },
        "CNTRLPLANE-5276": {
            "summary": "task", "status": "In Progress", "type": "Task",
            "parent": "CNTRLPLANE-5197",
        },
        "OSDOCS-24798": {
            "summary": "Docs epic", "status": "New", "type": "Epic",
        },
        "EXT-1": {
            "summary": "external related", "status": "In Progress",
            "type": "Story",
        },
        "OCPSTRAT-9": {
            "summary": "Iniciativa de ejemplo", "status": "To Do",
            "type": "Feature",
        },
        "OCPBUGS-777": {
            "summary": "bug", "status": "Verified", "type": "Bug",
            "parent": "CNTRLPLANE-5197",
        },
    }


def post_form(url, fields):
    data = urllib.parse.urlencode(fields).encode()
    req = urllib.request.Request(url, data=data, method="POST",
                                 headers={"Content-Type": "application/x-www-form-urlencoded"})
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


class JiraHttpTestBase(unittest.TestCase):
    prefix = "/portal"

    def setUp(self):
        self.jira = MockJira(_issues())
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["FACTORY_APP_PATH"] = self.prefix
        os.environ["FA_DATA_DIR"] = self.tmp.name
        os.environ["JIRA_BASE_URL"] = self.jira.base_url
        os.environ["JIRA_USER"] = "reader"
        os.environ["JIRA_TOKEN"] = "secret-token"
        self.addCleanup(self._restore_env)
        self.httpd = server.make_server("127.0.0.1", 0)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}{self.prefix}"

    def _restore_env(self):
        for key in ("FACTORY_APP_PATH", "FA_DATA_DIR", "JIRA_BASE_URL",
                    "JIRA_USER", "JIRA_TOKEN"):
            os.environ.pop(key, None)
        self.tmp.cleanup()
        self.httpd.storage.close()
        self.httpd.shutdown()
        self.jira.stop()

    def create(self, **fields):
        return post_form(self.base + "/api/releases", fields)

    def add_ref(self, reference, kind="related"):
        return post_form(self.base + "/api/add-reference",
                         {"reference": reference, "kind": kind})


class TestScopeHttp(JiraHttpTestBase):
    def test_create_discovers_full_hierarchy(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        # The map is present and rooted at the single initiative.
        self.assertIsNotNone(body["map"])
        inits = body["map"]["initiatives"]
        self.assertEqual(len(inits), 1)
        self.assertEqual(inits[0]["key"], "OCPSTRAT-4135")
        # The epic is discovered as a child.
        epic_keys = [c["key"] for c in inits[0]["children"]]
        self.assertIn("CNTRLPLANE-5197", epic_keys)
        # The six tasks are discovered under the epic.
        epic = [c for c in inits[0]["children"] if c["key"] == "CNTRLPLANE-5197"][0]
        task_keys = {c["key"] for c in epic["children"]}
        self.assertEqual(task_keys,
                         {"CNTRLPLANE-5198", "CNTRLPLANE-5199", "CNTRLPLANE-5200",
                          "CNTRLPLANE-5201", "CNTRLPLANE-5202", "CNTRLPLANE-5276",
                          "OCPBUGS-777"})
        # Public counts: 9 scope (root+epic+6 tasks+1 bug), 2 related (docs+ext).
        self.assertEqual(body["counts"]["scope_total"], 9)
        self.assertEqual(body["counts"]["related_total"], 2)

    def test_docs_related_not_in_scope(self):
        _, body = self.create(name="R", branch_cut="2026-12-31",
                              references="OCPSTRAT-4135")
        init = body["map"]["initiatives"][0]
        rel = [r["key"] for r in init["related"]]
        self.assertIn("OSDOCS-24798", rel)
        self.assertNotIn("OSDOCS-24798",
                         [c["key"] for c in init["children"]])

    def test_add_initiative_expands_scope(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        code, body = self.add_ref("OCPSTRAT-9", kind="initiative")
        self.assertEqual(code, 201)
        keys = {i["key"] for i in body["map"]["initiatives"]}
        self.assertEqual(keys, {"OCPSTRAT-4135", "OCPSTRAT-9"})
        self.assertEqual(body["counts"]["initiatives_total"], 2)

    def test_add_bug_directly(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        code, body = self.add_ref("OCPBUGS-777", kind="bug")
        self.assertEqual(code, 201)
        # The bug is already a descendant of the epic; it is not a new root.
        self.assertEqual(body["counts"]["initiatives_total"], 1)
        self.assertEqual(body["counts"]["scope_total"], 9)

    def test_invalid_reference_reports_error(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        code, body = self.add_ref("GITHUB-1")
        self.assertEqual(code, 400)
        self.assertEqual(body["errors"][0]["field"], "reference")

    def test_manual_addition_persists_across_restart(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        self.add_ref("OCPSTRAT-9", kind="initiative")
        # restart with the same storage dir
        self.httpd.storage.close()
        self.httpd.shutdown()
        httpd2 = server.make_server("127.0.0.1", 0)
        t2 = threading.Thread(target=httpd2.serve_forever, daemon=True)
        t2.start()
        try:
            base2 = f"http://127.0.0.1:{httpd2.server_address[1]}{self.prefix}"
            code, proj = get_json(base2 + "/api/projects")
            self.assertEqual(code, 200)
            keys = {i["key"] for i in proj["map"]["initiatives"]}
            self.assertEqual(keys, {"OCPSTRAT-4135", "OCPSTRAT-9"})
        finally:
            httpd2.storage.close()
            httpd2.shutdown()

    def test_repeated_reference_not_duplicated(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        self.add_ref("OCPSTRAT-4135", kind="initiative")  # same as the root
        _, body = get_json(self.base + "/api/projects")
        self.assertEqual(body["counts"]["initiatives_total"], 1)


if __name__ == "__main__":
    unittest.main()
