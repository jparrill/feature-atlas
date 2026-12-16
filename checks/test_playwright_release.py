"""TQ-0009: python3 -m unittest checks.test_playwright_release"""

import os
import threading
import unittest
from unittest import mock

from playwright.sync_api import expect, sync_playwright

from app.jira import JiraClient
from checks._harness import AppHarness
from tests.mock_github import MockGithub


class ReleaseFormTest(unittest.TestCase):
    def test_select_release_and_manage_refresh_settings(self):
        password = "only-used-in-this-local-test"
        self.enterContext(mock.patch.dict(os.environ, FA_ADMIN_PASSWORD=password))
        app = AppHarness()
        self.addCleanup(app.stop)
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(http_credentials={"username": "admin", "password": password},
                                    viewport={"width": 320, "height": 750})
            for name in ("OCP 5.2", "OCP 5.3"):
                page.request.post(app.base + "/api/releases", form={
                    "name": name, "branch_cut": "2027-03-31", "references": "OCPSTRAT-4135"})
            page.goto(app.url)
            expect(page.locator(".release-card")).to_have_count(2)
            expect(page.locator("#project-view")).to_be_hidden()
            page.locator(".release-card").filter(has_text="OCP 5.2").click()
            expect(page.locator("#release-name")).to_have_text("OCP 5.2")
            page.reload()
            expect(page.locator("#release-name")).to_have_text("OCP 5.2")
            page.get_by_role("link", name="Settings").click()
            page.locator("#jira-minutes").fill("15")
            page.locator("#github-minutes").fill("45")
            page.get_by_role("button", name="Save intervals").click()
            page.get_by_role("button", name="Pause PR updates for OCP 5.2").click()
            expect(page.get_by_role("button", name="Resume PR updates for OCP 5.2")).to_be_visible()
            expect(page.locator("#jira-minutes")).to_have_value("15")
            expect(page.locator("#github-minutes")).to_have_value("45")
            self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
            page.get_by_role("link", name="All releases").click()
            first = page.locator(".release-card").filter(has_text="OCP 5.2")
            expect(first).to_contain_text("PR updates paused")
            expect(page.locator(".release-card").filter(has_text="OCP 5.3")).not_to_contain_text("paused")
            first.click()
            expect(page.locator("#source-freshness")).to_contain_text("PR updates paused")
            browser.close()

    def test_shared_pr_is_visible_on_both_paths_but_counts_once(self):
        github = MockGithub()
        self.addCleanup(github.stop)
        with mock.patch.dict(os.environ, GITHUB_API_URL=github.base_url,
                             GITHUB_REPOS="openshift/hypershift", GITHUB_TOKEN="fixture"):
            app = AppHarness()
        self.addCleanup(app.stop)
        app.jira.issues.update({
            "CNTRLPLANE-5197": {"parent": "OCPSTRAT-4135", "type": "Epic", "summary": "Development",
                                "status": "New", "target_versions": ["openshift-5.2"]},
            "CNTRLPLANE-5200": {"parent": "CNTRLPLANE-5197", "type": "Story",
                                "summary": "Implementation", "status": "In Progress"},
            "CNTRLPLANE-5276": {"parent": "CNTRLPLANE-5197", "type": "Task", "summary": "Validation",
                                "status": "Closed", "dev_links": [{"repo": "openshift/hypershift", "number": 10612}]},
        })
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 320, "height": 750})
            page.request.post(app.base + "/api/releases", form={
                "name": "OCP-5.2", "branch_cut": "2027-03-31", "references": "OCPSTRAT-4135"})
            page.goto(app.url + "#OCPSTRAT-4135")
            epic = page.locator('[data-key="CNTRLPLANE-5197"] > .issue-row')
            expect(epic).to_contain_text("matching target: openshift-5.2")
            expect(epic).to_contain_text("2 PRs")  # Shared PR and its separate backport.
            for key in ("CNTRLPLANE-5200", "CNTRLPLANE-5276"):
                row = page.locator(f'[data-key="{key}"] [data-pr="openshift/hypershift#10612"]')
                expect(row).to_be_visible()
                expect(row).to_contain_text("Shared: CNTRLPLANE-5200, CNTRLPLANE-5276")
                expect(row).to_contain_text("@dev1")
            expect(page.locator('[data-pr="openshift/hypershift#10613"]')).to_have_count(1)
            self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
            browser.close()

    def test_release_sections_open_the_full_tree_and_support_deep_links(self):
        app = AppHarness()
        self.addCleanup(app.stop)
        app.jira.issues.update({
            "CNTRLPLANE-11": {"parent": "OCPSTRAT-4135", "type": "Epic", "summary": "First epic", "status": "New"},
            "CNTRLPLANE-12": {"parent": "CNTRLPLANE-11", "type": "Story", "summary": "Leaf", "status": "Closed"},
        })
        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 1360, "height": 850})
            page.request.post(app.base + "/api/releases", form={
                "name": "OCP 4.19", "branch_cut": "2026-12-31",
                "references": "OCPSTRAT-4135\nOCPSTRAT-9"})
            page.goto(app.url)
            page.locator(".release-card").click()
            entry = page.locator('#section-links [href="#OCPSTRAT-4135"]')
            expect(entry).to_contain_text("100%")
            entry.click()
            leaf = page.locator('#initiatives [data-key="CNTRLPLANE-12"]')
            expect(leaf).to_be_visible()
            expect(page.locator("#initiatives > li:visible")).to_have_count(1)
            expect(page.locator(".branch-progress:visible")).to_contain_text("1/1")
            page.locator("#collapse-all").click()
            expect(leaf).to_be_hidden()
            page.locator("#expand-all").click()
            expect(leaf).to_be_visible()
            page.set_viewport_size({"width": 320, "height": 750})
            page.reload()
            expect(leaf).to_be_visible()
            expect(page.locator("#section-picker")).to_have_value("OCPSTRAT-4135")
            self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
            page.select_option("#section-picker", "map")
            expect(page.locator("#overview")).to_be_visible()
            expect(page.locator("#initiatives > li:visible")).to_have_count(2)
            browser.close()

    def test_slow_refresh_keeps_the_map_readable_and_the_branch_open(self):
        app = AppHarness()
        self.addCleanup(app.stop)
        app.jira.issues["CNTRLPLANE-1"] = {
            "parent": "OCPSTRAT-4135", "type": "Epic", "summary": "Child", "status": "New"}
        resume = threading.Event()
        fetch = JiraClient.fetch_full

        def delayed(client, key):
            resume.wait(timeout=12)
            return fetch(client, key)

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(viewport={"width": 390, "height": 844})
            page.request.post(app.base + "/api/releases", form={
                "name": "OCP 4.19", "branch_cut": "2026-12-31", "references": "OCPSTRAT-4135"})
            page.goto(app.url)
            page.locator(".release-card").click()
            page.locator("#initiatives .toggle").first.click()
            child = page.locator('[data-key="CNTRLPLANE-1"]')
            expect(child).to_be_visible()
            app.jira.issues["CNTRLPLANE-1"]["status"] = "Closed"
            button = page.locator("#manual-refresh")
            with mock.patch.object(JiraClient, "fetch_full", delayed):
                try:
                    button.click()
                    expect(button).to_be_disabled()
                    expect(page.locator("#activity-steps")).to_contain_text("Reading Jira")
                    expect(page.locator("#activity-steps")).to_contain_text("Pending")
                    expect(child).to_contain_text("New")
                    self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
                finally:
                    resume.set()
                expect(child).to_contain_text("Closed")
                expect(child).to_be_visible()
                expect(button).to_be_enabled()
                page.locator("#activity summary").click()
                expect(page.locator("#activity-steps")).to_contain_text("Done")
            browser.close()

    def test_paste_eleven_jira_urls(self):
        keys = [f"OCPSTRAT-{n}" for n in (
            4135, 3926, 3955, 2180, 3951, 4071, 4009, 3679, 3150, 3232, 3968)]
        block = "\n".join(f"https://redhat.atlassian.net/browse/{k}" for k in keys)
        app = AppHarness()
        self.addCleanup(app.stop)
        app.jira.issues.update({
            k: {"summary": k, "status": "In Progress", "type": "Feature"}
            for k in keys
        })

        with sync_playwright() as pw:
            browser = pw.chromium.launch()
            page = browser.new_page(permissions=["clipboard-read", "clipboard-write"])
            page.goto(app.url)
            page.locator("#new-project").click()
            page.locator("#f-name").fill("OCP 4.19")
            page.locator("#f-branch-cut").fill("2026-12-31")
            page.evaluate("text => navigator.clipboard.writeText(text)", block)
            refs = page.locator("#f-references")
            refs.press("Control+v")
            expect(refs).to_have_value(block)
            with page.expect_response(lambda r: r.request.method == "POST") as creation:
                page.locator("#release-form button[type=submit]").click()
            self.assertEqual(creation.value.status, 201)
            expect(page.locator("#release-name")).to_have_text("OCP 4.19")
            saved = page.request.get(app.base + "/api/projects").json()["release"]
            self.assertCountEqual([r["key"] for r in saved["references"]], keys)
            browser.close()
