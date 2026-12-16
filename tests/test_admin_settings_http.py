"""Use the administration page through its real, prefixed HTTP routes."""

import base64
import http.client
import json
import os
from pathlib import Path
import re
import stat
import tempfile
import threading
import unittest
from unittest import mock
import urllib.parse

from app import server
from app.settings import GITHUB_API


class AdminSettingsHTTPTests(unittest.TestCase):
    prefix = "/feature-atlas"
    password = "fixture-admin-secret-1234567"
    jira_token = "fixture-jira-token"
    github_token = "fixture-github-token"

    def setUp(self):
        data_dir = tempfile.TemporaryDirectory()
        self.addCleanup(data_dir.cleanup)
        self.data_dir = Path(data_dir.name)
        env = mock.patch.dict(os.environ, {
            "FA_DATA_DIR": str(self.data_dir),
            "FA_ADMIN_PASSWORD": self.password,
            "FACTORY_APP_PATH": self.prefix,
        }, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.start_server()

    def start_server(self):
        self.httpd = server.make_server("127.0.0.1", 0, start_scheduler=False)
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        self.addCleanup(self.stop_server, self.httpd, self.thread)

    @staticmethod
    def stop_server(httpd, thread):
        if thread.is_alive():
            httpd.shutdown()
            thread.join()
            httpd.server_close()
            httpd.storage.close()

    def request(self, method="GET", path="/admin/settings", form=None, *, auth=True):
        headers = {}
        body = None
        if form is not None:
            body = urllib.parse.urlencode(form)
            headers["Content-Type"] = "application/x-www-form-urlencoded"
        if auth:
            encoded = base64.b64encode(f"admin:{self.password}".encode()).decode()
            headers["Authorization"] = "Basic " + encoded
        connection = http.client.HTTPConnection(*self.httpd.server_address, timeout=5)
        try:
            connection.request(method, self.prefix + path, body=body, headers=headers)
            response = connection.getresponse()
            return response.status, response.headers, response.read().decode()
        finally:
            connection.close()

    def csrf(self):
        code, headers, body = self.request()
        self.assertEqual(code, 200)
        self.assertEqual(headers["Cache-Control"], "no-store")
        return re.search(r'name="csrf" value="([a-f0-9]+)"', body)[1]

    def save_jira(self, csrf, **overrides):
        return self.request("POST", form={
            "csrf": csrf, "source": "jira", "action": "save",
            "base_url": "https://redhat.atlassian.net", "user": "reader@example.test",
            "token": self.jira_token, **overrides,
        })

    def test_settings_require_admin_and_csrf(self):
        self.assertEqual(self.request(auth=False)[0], 401)
        self.assertEqual(self.request("POST", form={"source": "jira"}, auth=False)[0], 401)
        self.assertEqual(self.save_jira("invalid")[0], 403)
        self.assertFalse((self.data_dir / "integration-settings.json").exists())
        del os.environ["FA_ADMIN_PASSWORD"]
        self.assertEqual(self.request()[0], 503)
        password_file = self.data_dir / "admin-password"
        password_file.write_text(self.password + "\n", encoding="utf-8")
        password_file.chmod(0o600)
        self.assertEqual(self.request()[0], 200)

    def test_invalid_jira_destination_cannot_reuse_credentials(self):
        csrf = self.csrf()
        for origin in ("http://redhat.atlassian.net", "https://redhat.atlassian.net.example.test",
                       "https://redhat.atlassian.net@other.example.test", "https://redhat.atlassian.net/api"):
            with self.subTest(origin=origin):
                status, _, page = self.save_jira(csrf, base_url=origin)
                self.assertEqual(status, 400)
                self.assertNotIn(self.jira_token, page)
        self.assertEqual(self.save_jira(csrf)[0], 303)
        self.assertEqual(self.save_jira(csrf, token="", user="other@example.test")[0], 400)
        self.assertEqual(self.save_jira(csrf, token="", base_url="https://jira.svc.redhat.com")[0], 400)
        self.assertEqual(self.save_jira(csrf, token="")[0], 303)

    def test_schedule_and_pause_require_admin_and_survive_restart(self):
        release = self.httpd.storage.create_release({
            "name": "OCP 5.2", "branch_cut": "2027-03-31", "feature_freeze": None,
            "code_freeze": None, "references": [{"key": "OCPSTRAT-4135"}]})
        form = {"source": "schedule", "csrf": self.csrf(), "jira_minutes": "10", "github_minutes": "45"}
        self.assertEqual(self.request("POST", form=form, auth=False)[0], 401)
        self.assertEqual(self.request("POST", form=form)[0], 303)
        for value in ("0", "1441", "3.5", "bad", ""):
            self.assertEqual(self.request("POST", form={**form, "jira_minutes": value})[0], 400)
        toggle = {"source": "pr_updates", "action": "pause", "release": release, "csrf": form["csrf"]}
        self.assertEqual(self.request("POST", form={**toggle, "csrf": ""})[0], 403)
        self.assertEqual(self.request("POST", form={**toggle, "release": 999})[0], 400)
        self.assertEqual(self.request("POST", form=toggle)[0], 303)
        self.stop_server(self.httpd, self.thread)
        self.start_server()
        self.assertEqual(server.refresh_intervals(self.httpd.storage), {"jira": 600, "github": 2700})
        self.assertTrue(self.httpd.storage.pr_paused(release))
        self.assertEqual(self.request("POST", form={**toggle, "action": "resume"})[0], 303)
        self.assertFalse(self.httpd.storage.pr_paused(release))

    def test_saved_settings_are_used_by_release_refresh_and_survive_restart(self):
        csrf = self.csrf()
        status, headers, _ = self.save_jira(csrf)
        self.assertEqual((status, headers["Location"]), (303, self.prefix + "/admin/settings?saved=1"))
        path = self.data_dir / "integration-settings.json"
        # A previous version saved a repo list alongside the token.
        saved = json.loads(path.read_text())
        saved["github"] = {"api_url": GITHUB_API, "repos": ["openshift/hypershift"],
                           "token": self.github_token}
        path.write_text(json.dumps(saved))
        page = self.request()[2]
        self.assertIn("Token configured", page.split('id="github-settings"', 1)[1])
        self.assertNotIn("Allowed repositories", page)
        status, _, _ = self.request("POST", form={
            "csrf": csrf, "source": "github", "action": "save",
            "token": "",
        })
        self.assertEqual(status, 303)
        self.assertEqual(stat.S_IMODE(path.stat().st_mode), 0o600)
        self.assertNotIn("repos", json.loads(path.read_text())["github"])
        self.stop_server(self.httpd, self.thread)
        self.start_server()
        with mock.patch.object(server, "run_refresh", return_value={"refreshed": True}) as refresh:
            code, _, _ = self.request("POST", "/api/releases", form={
                "name": "OCP-5.2", "branch_cut": "2027-03-31", "references": "OCPSTRAT-4135",
            }, auth=False)
        self.assertEqual(code, 201)
        refresh.assert_called_once()
        _, jira, _, github = refresh.call_args.args
        self.assertEqual((jira.base_url, jira.user, jira.token),
                         ("https://redhat.atlassian.net", "reader@example.test", self.jira_token))
        self.assertEqual((github.api_url, github.token), (GITHUB_API, self.github_token))
        for path in ("/admin/settings", "/api/status", "/api/projects?cached=1"):
            code, _, body = self.request(path=path)
            self.assertEqual(code, 200)
            for secret in (self.password, self.jira_token, self.github_token):
                self.assertNotIn(secret, body)

    def test_reset_restores_server_environment_without_changing_the_other_source(self):
        csrf = self.csrf()
        os.environ["JIRA_BASE_URL"] = "https://jira.svc.redhat.com"
        os.environ["JIRA_TOKEN"] = "environment-token"
        self.assertEqual(self.save_jira(csrf)[0], 303)
        self.assertEqual(self.request("POST", form={
            "csrf": csrf, "source": "github", "action": "save",
            "token": self.github_token,
        })[0], 303)
        self.assertEqual(self.request("POST", form={
            "csrf": csrf, "source": "jira", "action": "reset",
        })[0], 303)
        saved = json.loads((self.data_dir / "integration-settings.json").read_text())
        self.assertEqual(set(saved), {"github"})
        self.stop_server(self.httpd, self.thread)
        self.start_server()
        _, _, body = self.request(path="/api/status", auth=False)
        self.assertTrue(json.loads(body)["jira_configured"])
        self.assertNotIn("environment-token", body)
