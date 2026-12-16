"""TQ-0009: python3 -m unittest checks.test_playwright_release"""

import unittest

from playwright.sync_api import expect, sync_playwright

from checks._harness import AppHarness


class ReleaseFormTest(unittest.TestCase):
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
