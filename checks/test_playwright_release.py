"""TQ-0009: python3 -m unittest checks.test_playwright_release"""

import threading
import unittest
from unittest import mock

from playwright.sync_api import expect, sync_playwright

from app.jira import JiraClient
from checks._harness import AppHarness


class ReleaseFormTest(unittest.TestCase):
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
            page.locator("#initiatives .toggle").first.click()
            child = page.locator('[data-key="CNTRLPLANE-1"]')
            expect(child).to_be_visible()
            app.jira.issues["CNTRLPLANE-1"]["status"] = "Closed"
            button = page.locator("#manual-refresh")
            with mock.patch.object(JiraClient, "fetch_full", delayed):
                try:
                    button.click()
                    expect(button).to_be_disabled()
                    expect(page.locator("#activity-steps")).to_contain_text("Consultando Jira")
                    expect(page.locator("#activity-steps")).to_contain_text("Pendiente")
                    expect(child).to_contain_text("New")
                    self.assertFalse(page.evaluate("document.documentElement.scrollWidth > innerWidth"))
                finally:
                    resume.set()
                expect(child).to_contain_text("Closed")
                expect(child).to_be_visible()
                expect(button).to_be_enabled()
                page.locator("#activity summary").click()
                expect(page.locator("#activity-steps")).to_contain_text("Listo")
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
