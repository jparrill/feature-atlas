"""Integration tests: the real HTTP server against a local mock Jira."""

import json
import os
import tempfile
import threading
import unittest
import urllib.error
import urllib.parse
import urllib.request

from app import jira, server
from tests.mock_jira import MockJira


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


class ReleaseHttpTestBase(unittest.TestCase):
    prefix = "/portal"

    def setUp(self):
        self.jira = MockJira()
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["FACTORY_APP_PATH"] = self.prefix
        os.environ["FA_DATA_DIR"] = self.tmp.name
        os.environ["JIRA_BASE_URL"] = self.jira.base_url
        os.environ["JIRA_USER"] = "reader"
        os.environ["JIRA_TOKEN"] = "secret-token"
        self.saved = {}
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


class TestReleaseHttp(ReleaseHttpTestBase):
    def test_status_under_prefix(self):
        code, body = get_json(self.base + "/api/status")
        self.assertEqual(code, 200)
        self.assertEqual(body["status"], "ok")
        self.assertEqual(body["app_path"], self.prefix)
        self.assertTrue(body["jira_configured"])
        # no secrets in the response
        text = json.dumps(body)
        self.assertNotIn("secret-token", text)

    def test_root_serves_page(self):
        with urllib.request.urlopen(self.base + "/") as resp:
            html = resp.read().decode()
        self.assertIn('id="new-project"', html)
        self.assertIn('id="project-form"', html)
        self.assertIn('id="project-form-title"', html)
        self.assertIn("Nueva release", html)
        self.assertIn(self.prefix + "/static/app.css", html)

    def test_static_assets_under_prefix(self):
        with urllib.request.urlopen(self.base + "/static/app.js") as resp:
            self.assertEqual(resp.status, 200)
            self.assertIn("new-project", resp.read().decode())

    def test_invalid_release_reports_field_errors(self):
        code, body = self.create(name="", branch_cut="nope", references="GITHUB-1")
        self.assertEqual(code, 400)
        fields = {e["field"] for e in body["errors"]}
        self.assertTrue({"name", "branch_cut", "references"} <= fields)
        # nothing persisted
        code2, proj = get_json(self.base + "/api/projects")
        self.assertIsNone(proj["release"])

    def test_valid_release_persists_and_survives_restart(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            feature_freeze="2026-12-15", code_freeze="",
            references="OCPSTRAT-4135\nhttps://jira.svc.redhat.com/browse/OCPSTRAT-9")
        self.assertEqual(code, 201)
        self.assertEqual([i["key"] for i in body["items"]],
                         ["OCPSTRAT-4135", "OCPSTRAT-9"])
        item = body["items"][0]
        self.assertEqual(item["title"], "Deterministic LB IP, Day 1")
        self.assertEqual(item["status"], "In Progress")
        self.assertIn("/browse/OCPSTRAT-4135", item["url"])
        # header data
        self.assertEqual(body["header"]["release"], "OCP 4.19")
        self.assertEqual(body["header"]["deadline"], "2026-12-31")
        self.assertEqual(body["sync"]["state"], "ok")

        # restart: new storage dir? no — same dir; new server process reads the DB
        self.httpd.storage.close()
        self.httpd.shutdown()
        # same FA_DATA_DIR: a new server process reads the persisted DB
        httpd2 = server.make_server("127.0.0.1", 0)
        t2 = threading.Thread(target=httpd2.serve_forever, daemon=True)
        t2.start()
        try:
            base2 = f"http://127.0.0.1:{httpd2.server_address[1]}{self.prefix}/"
            code2, proj = get_json(base2 + "api/projects")
            self.assertEqual(code2, 200)
            self.assertEqual(proj["release"]["name"], "OCP 4.19")
            self.assertEqual(len(proj["items"]), 2)
        finally:
            httpd2.storage.close()
            httpd2.shutdown()

    def test_equivalent_references_normalized(self):
        code, body = self.create(
            name="R", branch_cut="2026-12-31",
            references="OCPSTRAT-4135\nhttps://jira.svc.redhat.com/browse/OCPSTRAT-4135")
        self.assertEqual(code, 201)
        self.assertEqual(len(body["items"]), 1)

    def test_jira_down_still_persists_and_recoverable_error(self):
        self.jira.fail = True
        code, body = self.create(
            name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        self.assertEqual(code, 201)  # config saved before discovery
        self.assertEqual(body["sync"]["state"], "error")
        self.assertTrue(all(i.get("error") for i in body["items"]))
        # recoverable: retry after Jira comes back
        self.jira.fail = False
        code2, body2 = post_form(self.base + "/api/retry", {})
        self.assertEqual(code2, 200)
        self.assertEqual(body2["sync"]["state"], "ok")
        self.assertEqual(body2["items"][0]["title"], "Deterministic LB IP, Day 1")

    def test_no_secrets_in_responses(self):
        self.create(name="R", branch_cut="2026-12-31", references="OCPSTRAT-4135")
        _, proj = get_json(self.base + "/api/projects")
        self.assertNotIn("secret-token", json.dumps(proj))

    def test_path_outside_prefix_not_found(self):
        code, _ = get_json(f"http://127.0.0.1:{self.httpd.server_address[1]}/api/status")
        self.assertEqual(code, 404)


if __name__ == "__main__":
    unittest.main()
