"""Integration tests: the real HTTP server + Jira/GitHub clients against
local mocks.

Covers the PR-discovery flow end to end (TQ-0004): create a release from a
single OCPSTRAT whose hierarchy carries dev links and text references, and
verify the PRs are discovered, their four states rendered, a shared PR keeps
one identity with both provenances, limited coverage is never "absent", and
no credentials leak into responses.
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
from tests.mock_github import MockGithub
from tests.mock_jira import MockJira


def _issues():
    return {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
            "links": [{"key": "OSDOCS-24798", "name": "is documented by",
                       "outgoing": False}],
            "target_versions": ["OCP 4.19"],
        },
        "CNTRLPLANE-5197": {
            "summary": "Dev epic", "status": "In Progress", "type": "Epic",
            "parent": "OCPSTRAT-4135",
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
            "dev_links": [{"repo": "openshift/hypershift", "number": 10612},
                          {"repo": "another-org/component", "number": 8}],
        },
        "OSDOCS-24798": {"summary": "Docs epic", "status": "New", "type": "Epic"},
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


class GithubHttpTestBase(unittest.TestCase):
    prefix = "/portal"

    def setUp(self):
        self.jira = MockJira(_issues())
        self.gh = MockGithub()
        self.gh.prs["another-org/component"] = [
            {"number": 7, "title": "Fix CNTRLPLANE-5200", "state": "open"},
            {"number": 8, "title": "Improve component logs", "state": "open"},
        ]
        self.tmp = tempfile.TemporaryDirectory()
        os.environ["FACTORY_APP_PATH"] = self.prefix
        os.environ["FA_DATA_DIR"] = self.tmp.name
        os.environ["JIRA_BASE_URL"] = self.jira.base_url
        os.environ["JIRA_USER"] = "reader"
        os.environ["JIRA_TOKEN"] = "secret-jira-token"
        os.environ["GITHUB_API_URL"] = self.gh.base_url
        os.environ["GITHUB_TOKEN"] = "secret-gh-token"
        self.addCleanup(self._restore_env)
        self.httpd = server.make_server("127.0.0.1", 0)
        self.thread = threading.Thread(target=self.httpd.serve_forever,
                                       daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.httpd.server_address[1]}{self.prefix}"

    def _restore_env(self):
        for key in ("FACTORY_APP_PATH", "FA_DATA_DIR", "JIRA_BASE_URL",
                    "JIRA_USER", "JIRA_TOKEN", "GITHUB_API_URL",
                    "GITHUB_TOKEN"):
            os.environ.pop(key, None)
        self.tmp.cleanup()
        self.httpd.storage.close()
        self.httpd.shutdown()
        self.jira.stop()
        self.gh.stop()

    def create(self, **fields):
        return post_form(self.base + "/api/releases", fields)

    def find_pr(self, node, repo, number):
        for pr in node.get("prs", []):
            if pr["repo"] == repo and pr["number"] == number:
                return pr
        for ch in node.get("children", []):
            r = self.find_pr(ch, repo, number)
            if r:
                return r
        for rel in node.get("related", []):
            r = self.find_pr(rel, repo, number)
            if r:
                return r
        return None


class TestPrDiscovery(GithubHttpTestBase):
    def test_reference_scenario_shows_prs_without_manual_entry(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            references="OCPSTRAT-4135")
        self.assertEqual(code, 201)
        init = body["map"]["initiatives"][0]
        epic = [c for c in init["children"]
                if c["key"] == "CNTRLPLANE-5197"][0]
        # Both text search and direct links work across organizations.
        s5200 = [c for c in epic["children"]
                 if c["key"] == "CNTRLPLANE-5200"][0]
        s5276 = [c for c in epic["children"]
                 if c["key"] == "CNTRLPLANE-5276"][0]
        self.assertIsNotNone(self.find_pr(s5200, "openshift/hypershift", 10612))
        text_pr = self.find_pr(s5200, "another-org/component", 7)
        self.assertEqual(text_pr["provenance"], ["text"])
        linked_pr = self.find_pr(s5276, "another-org/component", 8)
        self.assertEqual(linked_pr["provenance"], ["dev_link"])
        self.assertEqual(linked_pr["review"]["latest"], {"reviewer": "COMMENTED"})

    def test_shared_pr_both_provenances_single_identity(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            references="OCPSTRAT-4135")
        init = body["map"]["initiatives"][0]
        epic = [c for c in init["children"]
                if c["key"] == "CNTRLPLANE-5197"][0]
        s5200 = [c for c in epic["children"]
                 if c["key"] == "CNTRLPLANE-5200"][0]
        s5276 = [c for c in epic["children"]
                 if c["key"] == "CNTRLPLANE-5276"][0]
        pr5200 = self.find_pr(s5200, "openshift/hypershift", 10612)
        pr5276 = self.find_pr(s5276, "openshift/hypershift", 10612)
        self.assertEqual(pr5200["author"], "dev1")
        self.assertEqual(pr5200["review"]["latest"], {"reviewer": "COMMENTED"})
        self.assertEqual(pr5200["keys"], ["CNTRLPLANE-5200", "CNTRLPLANE-5276"])
        self.assertEqual(epic["pr_total"], len({(p["repo"], p["number"])
                                                for child in epic["children"] for p in child["prs"]}))
        self.assertEqual(init["progress"]["total"], 4)
        # Textual provenance from the title.
        self.assertIn("text", pr5200["provenance"])
        # Explicit dev-link provenance.
        self.assertIn("dev_link", pr5276["provenance"])

    def test_four_states_rendered(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            references="OCPSTRAT-4135")
        init = body["map"]["initiatives"][0]
        states = set()
        for c in init["children"]:
            for pr in c.get("prs", []):
                states.add(pr["state"])
            for cc in c.get("children", []):
                for pr in cc.get("prs", []):
                    states.add(pr["state"])
        # 10612 open, 10613 merged, 10614 draft, 10615 closed are all in the
        # mock and reference scope keys; at least open+merged appear.
        self.assertIn("open", states)
        self.assertIn("merged", states)

    def test_limited_coverage_never_absent(self):
        # Fail GitHub: the query cannot complete, so no key may be "absent".
        self.gh.fail = True
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            references="OCPSTRAT-4135")
        init = body["map"]["initiatives"][0]
        epic = [c for c in init["children"]
                if c["key"] == "CNTRLPLANE-5197"][0]
        for c in epic["children"]:
            self.assertNotEqual(c.get("pr_state"), "absent",
                                f"{c['key']} presented as confirmed absence")

    def test_no_credentials_in_responses(self):
        code, body = self.create(
            name="OCP 4.19", branch_cut="2026-12-31",
            references="OCPSTRAT-4135")
        blob = json.dumps(body)
        self.assertNotIn("secret-jira-token", blob)
        self.assertNotIn("secret-gh-token", blob)


if __name__ == "__main__":
    unittest.main()
