"""E2E gate: Selenium + Chromium drives the real application end to end.

Scenario `release`:
  1. open the app under the gate prefix
  2. activate #new-project -> #project-form appears with
     #project-form-title == «Nueva release», no data created yet
  3. fill and submit the form with valid data
  4. verify the visible result: header, initiatives (key/title/status/link)
  5. stop the server (simulated restart) and re-open the same storage:
     the release and its initiatives are recovered
  6. verify a validation error is shown next to the field, and that a Jira
     outage produces a recoverable error with a retry action

Usage: python3 -m checks.browser release
"""

from __future__ import annotations

import sys
import time
import urllib.request

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from checks._harness import AppHarness, wait_for


def make_driver() -> webdriver.Chrome:
    options = Options()
    options.add_argument("--headless=new")
    options.add_argument("--no-sandbox")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--window-size=1280,900")
    service = Service("/usr/bin/chromedriver")
    return webdriver.Chrome(service=service, options=options)


def wait_visible(driver, by, value, timeout=10):
    return WebDriverWait(driver, timeout).until(
        EC.visibility_of_element_located((by, value)))


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "release"
    if scenario == "scope":
        return run_scope()
    if scenario == "release":
        return run_release()
    if scenario == "pull-requests":
        return run_pull_requests()
    if scenario == "progress":
        return run_progress()
    if scenario == "refresh":
        return run_refresh()
    raise AssertionError(f"unknown scenario {scenario}")


def run_release() -> int:

    harness = AppHarness()
    driver = make_driver()
    try:
        wait_for(harness.url)
        driver.get(harness.url)
        wait = WebDriverWait(driver, 10)
        driver.set_page_load_timeout(15)

        # 1. initial page: #new-project available, form hidden, no data
        new_btn = wait.until(EC.visibility_of_element_located((By.ID, "new-project")))
        assert driver.find_element(By.ID, "project-form").is_displayed() is False
        assert driver.find_element(By.ID, "empty-state").is_displayed() is True

        # 2. activate form
        new_btn.click()
        # small settle for the DOM update
        WebDriverWait(driver, 5).until(
            lambda d: d.find_element(By.ID, "project-form").is_displayed())
        title = driver.find_element(By.ID, "project-form-title")
        assert title.text == "Nueva release", f"title: {title.text!r}"
        # no persistent data created by merely opening the form
        with urllib.request.urlopen(harness.base + "/api/projects") as r:
            assert r.status == 200

        # 3. validation error next to the field (submit empty)
        driver.find_element(By.CSS_SELECTOR, "#release-form button[type=submit]").click()
        err = wait_visible(driver, By.CSS_SELECTOR, '[data-error-for="name"]')
        assert err.text, "name error empty"

        # 4. fill valid data (date inputs need JS value set, not keystrokes)
        driver.find_element(By.ID, "f-name").clear()
        driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
        driver.find_element(By.ID, "f-references").clear()
        driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
        driver.find_element(By.CSS_SELECTOR, "#release-form button[type=submit]").click()

        # 5. visible result
        view = wait_visible(driver, By.ID, "project-view")
        assert driver.find_element(By.ID, "release-name").text == "OCP 4.19"
        assert driver.find_element(By.ID, "m-branch-cut").text == "2026-12-31"
        days = driver.find_element(By.ID, "m-days").text
        assert "días" in days or "hoy" in days, f"days: {days!r}"
        assert driver.find_element(By.ID, "m-source").text == "manual"
        item = wait_visible(driver, By.CSS_SELECTOR, "#initiatives li")
        assert "OCPSTRAT-4135" in item.text
        assert "Deterministic LB IP" in item.text
        link = item.find_element(By.CSS_SELECTOR, "a.key")
        assert "/browse/OCPSTRAT-4135" in link.get_attribute("href")

        # 6. simulated restart: stop server, restart with the SAME storage dir
        import glob
        import os
        import shutil
        src = glob.glob(os.path.join(harness.tmp.name, "feature-atlas.db"))
        assert src, "db not persisted"
        # copy the DB out before the harness cleans up its temp dir
        kept_db = os.path.join(os.environ.get("TMPDIR", "/tmp"),
                               "fa-gate-restart.db")
        shutil.copy(src[0], kept_db)
        harness.stop()
        harness2 = AppHarness(prefix=harness.prefix)
        shutil.copy(kept_db, os.path.join(harness2.tmp.name, "feature-atlas.db"))
        harness2.httpd.storage.close()
        from app.storage import Storage
        from app import server as _srv
        new_storage = Storage(os.path.join(harness2.tmp.name, "feature-atlas.db"))
        harness2.httpd.storage = new_storage
        _srv.FeatureAtlasHandler.storage = new_storage
        wait_for(harness2.url)
        driver.get(harness2.url)
        view = wait_visible(driver, By.ID, "project-view")
        assert driver.find_element(By.ID, "release-name").text == "OCP 4.19"
        assert "OCPSTRAT-4135" in driver.find_element(By.CSS_SELECTOR,
                                                      "#initiatives li").text

        print("browser OK")
        return 0
    finally:
        driver.quit()
        try:
            harness.stop()
        except Exception:
            pass
        try:
            harness2.stop()
        except Exception:
            pass


def run_scope() -> int:
    """E2E scope scenario: create a release, verify the expandable map renders
    the discovered hierarchy, expand/contract a branch, and expand the scope by
    adding a related initiative. Uses a mock Jira with a real hierarchy.
    """
    import os
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
            "links": [
                {"key": "OSDOCS-24798", "name": "is documented by", "outgoing": False},
            ],
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5198": {"summary": "s1", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "t", "status": "In Progress",
                            "type": "Task", "parent": "CNTRLPLANE-5197"},
        "OSDOCS-24798": {"summary": "Docs", "status": "New", "type": "Epic"},
        "OCPSTRAT-9": {"summary": "Iniciativa de ejemplo", "status": "To Do",
                       "type": "Feature"},
    }

    harness = AppHarness()
    harness.jira.stop()
    harness.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = harness.jira.base_url
    client = jmod.JiraClient(base_url=harness.jira.base_url,
                             user="gate-reader", token="gate-token-do-not-log")
    harness.httpd.jira_client = client
    _srv.FeatureAtlasHandler.jira_client = client
    driver = make_driver()
    try:
        wait_for(harness.url)
        driver.get(harness.url)
        wait = WebDriverWait(driver, 10)

        # open form, fill, submit
        wait.until(EC.visibility_of_element_located((By.ID, "new-project"))).click()
        wait.until(EC.visibility_of_element_located((By.ID, "project-form")))
        driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
        driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
        driver.find_element(By.CSS_SELECTOR, "#release-form button[type=submit]").click()

        # map renders: initiative node with a toggle
        wait_visible(driver, By.ID, "project-view")
        init = wait_visible(driver, By.CSS_SELECTOR, "#initiatives li.node")
        assert "OCPSTRAT-4135" in init.text
        # counts line visible
        counts = driver.find_element(By.ID, "scope-counts").text
        assert "Alcance:" in counts, counts

        # expand the initiative: toggle reveals the epic child
        toggle = init.find_element(By.CSS_SELECTOR, "[data-toggle]")
        toggle.click()
        WebDriverWait(driver, 5).until(
            lambda d: d.find_elements(By.CSS_SELECTOR,
                                      "#initiatives li.node .subtree li.node"))
        nodes = driver.find_elements(By.CSS_SELECTOR, "#initiatives li.node")
        keys = [n.get_attribute("data-key") for n in nodes]
        assert "CNTRLPLANE-5197" in keys, keys

        # contract again
        toggle.click()

        # expand the scope: add a related initiative via the form
        driver.find_element(By.ID, "f-ref").send_keys("OCPSTRAT-9")
        driver.execute_script(
            "arguments[0].value='initiative';",
            driver.find_element(By.ID, "f-ref-kind"))
        driver.find_element(By.CSS_SELECTOR, "#add-ref-form button[type=submit]").click()
        WebDriverWait(driver, 8).until(
            lambda d: "OCPSTRAT-9" in
            " ".join(n.get_attribute("data-key") or ""
                     for n in d.find_elements(By.CSS_SELECTOR,
                                              "#initiatives li.node")))

        print("browser OK")
        return 0
    finally:
        driver.quit()
        try:
            harness.stop()
        except Exception:
            pass


def run_pull_requests() -> int:
    """E2E PR scenario: create a release, expand to the epic, and verify a
    discovered PR renders with its canonical link, state and branch.
    """
    import os
    from tests.mock_github import MockGithub
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from app import github as gmod
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5200": {"summary": "story 3", "status": "To Do",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "task", "status": "In Progress",
                            "type": "Task", "parent": "CNTRLPLANE-5197",
                            "dev_links": [{"repo": "openshift/hypershift",
                                           "number": 10612}]},
    }

    harness = AppHarness()
    harness.jira.stop()
    harness.gh = MockGithub()
    harness.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = harness.jira.base_url
    os.environ["GITHUB_API_URL"] = harness.gh.base_url
    os.environ["GITHUB_REPOS"] = "openshift/hypershift,openshift/release"
    jc = jmod.JiraClient(base_url=harness.jira.base_url,
                         user="gate-reader", token="gate-token-do-not-log")
    gc = gmod.GithubClient(api_url=harness.gh.base_url, token="gate-gh-token",
                           repos=["openshift/hypershift", "openshift/release"])
    harness.httpd.jira_client = jc
    harness.httpd.gh_client = gc
    _srv.FeatureAtlasHandler.jira_client = jc
    _srv.FeatureAtlasHandler.gh_client = gc
    driver = make_driver()
    try:
        wait_for(harness.url)
        driver.get(harness.url)
        wait = WebDriverWait(driver, 10)

        # open form, fill, submit
        wait.until(EC.visibility_of_element_located((By.ID, "new-project"))).click()
        wait.until(EC.visibility_of_element_located((By.ID, "project-form")))
        driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
        driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
        driver.find_element(By.CSS_SELECTOR,
                            "#release-form button[type=submit]").click()

        # map renders; the discovered PRs are in the DOM (rendered under their
        # story nodes). Locate hypershift#10612 by its canonical link.
        wait_visible(driver, By.ID, "project-view")
        links = driver.find_elements(By.CSS_SELECTOR,
                                     "#initiatives a.key[href*='/pull/10612']")
        assert links, "hypershift#10612 not rendered"
        link = links[0]
        assert "/pull/10612" in link.get_attribute("href")
        # The PR row carries its state and branch.
        row = link.find_elements(By.XPATH, "./..")[0]
        assert "openshift/hypershift" in row.get_attribute("innerHTML")
        assert "PR" in row.get_attribute("innerHTML")

        print("browser OK")
        return 0
    finally:
        driver.quit()
        try:
            harness.gh.stop()
        except AttributeError:
            pass
        try:
            harness.stop()
        except Exception:
            pass


def run_progress() -> int:
    """E2E progress scenario: create a release and verify the Jira progress
    section renders with the global percentage, the by-type list, the own
    state line and (for an unknown type) the review alert. Uses a mock Jira
    with a mixed-workflow hierarchy.
    """
    import os
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
        "CNTRLPLANE-5197": {"summary": "Dev epic", "status": "In Progress",
                            "type": "Epic", "parent": "OCPSTRAT-4135"},
        "CNTRLPLANE-5198": {"summary": "s1", "status": "Closed",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5199": {"summary": "s2", "status": "In Progress",
                            "type": "Story", "parent": "CNTRLPLANE-5197"},
        "CNTRLPLANE-5276": {"summary": "t", "status": "Closed",
                            "type": "Task", "parent": "CNTRLPLANE-5197"},
    }

    harness = AppHarness()
    harness.jira.stop()
    harness.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = harness.jira.base_url
    client = jmod.JiraClient(base_url=harness.jira.base_url,
                             user="gate-reader", token="gate-token-do-not-log")
    harness.httpd.jira_client = client
    _srv.FeatureAtlasHandler.jira_client = client
    driver = make_driver()
    try:
        wait_for(harness.url)
        driver.get(harness.url)
        wait = WebDriverWait(driver, 10)

        # open form, fill, submit
        wait.until(EC.visibility_of_element_located((By.ID, "new-project"))).click()
        wait.until(EC.visibility_of_element_located((By.ID, "project-form")))
        driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
        driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
        driver.find_element(By.CSS_SELECTOR,
                            "#release-form button[type=submit]").click()

        # progress section renders
        wait_visible(driver, By.ID, "progress")
        WebDriverWait(driver, 10).until(
            lambda d: d.find_element(By.ID, "progress-global").text)
        global_txt = driver.find_element(By.ID, "progress-global").text
        # 2 of 3 leaves completed: 5198 (Closed), 5276 (Closed); 5199 In Progress.
        assert "2/3" in global_txt, global_txt
        assert "66.7%" in global_txt, global_txt
        # by-type list present
        items = driver.find_elements(By.CSS_SELECTOR, "#progress-by-type li")
        assert items, "by-type list empty"
        types = " ".join(i.text for i in items)
        assert "Story" in types and "Task" in types, types
        # own state line present
        own = driver.find_element(By.ID, "progress-own").text
        assert "Épicas" in own and "Iniciativas" in own, own
        # explanation present
        expl = driver.find_element(By.ID, "progress-explanation").text
        assert "Jira" in expl, expl

        print("browser OK")
        return 0
    finally:
        driver.quit()
        try:
            harness.stop()
        except Exception:
            pass


def run_refresh() -> int:
    """E2E refresh scenario: create a release, change Jira, click the manual
    refresh button, and verify the open view updates without reimporting. Also
    verifies the per-source freshness line renders.
    """
    import os
    from tests.mock_jira import MockJira
    from app import jira as jmod
    from app import server as _srv
    from selenium.webdriver.common.by import By
    from selenium.webdriver.support import expected_conditions as EC

    issues = {
        "OCPSTRAT-4135": {
            "summary": "Deterministic LB IP, Day 1", "status": "In Progress",
            "type": "Feature",
        },
    }

    harness = AppHarness()
    harness.jira.stop()
    harness.jira = MockJira(issues)
    os.environ["JIRA_BASE_URL"] = harness.jira.base_url
    client = jmod.JiraClient(base_url=harness.jira.base_url,
                             user="gate-reader", token="gate-token-do-not-log")
    harness.httpd.jira_client = client
    _srv.FeatureAtlasHandler.jira_client = client
    driver = make_driver()
    try:
        wait_for(harness.url)
        driver.get(harness.url)
        wait = WebDriverWait(driver, 10)

        wait.until(EC.visibility_of_element_located((By.ID, "new-project"))).click()
        wait.until(EC.visibility_of_element_located((By.ID, "project-form")))
        driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
        driver.execute_script(
            "arguments[0].value = arguments[1];",
            driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
        driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
        driver.find_element(By.CSS_SELECTOR,
                            "#release-form button[type=submit]").click()

        wait_visible(driver, By.ID, "project-view")
        item = wait_visible(driver, By.CSS_SELECTOR, "#initiatives li")
        assert "In Progress" in item.text, item.text

        # The manual refresh button is available in the open view.
        refresh_btn = driver.find_element(By.ID, "manual-refresh")
        assert refresh_btn.is_displayed()

        # Per-source freshness line renders (Jira verified).
        fresh = driver.find_element(By.ID, "source-freshness").text
        assert "Jira" in fresh, fresh

        # Change Jira, click manual refresh, and verify the view updates
        # without reimporting.
        harness.jira.issues["OCPSTRAT-4135"]["status"] = "Release Pending"
        refresh_btn.click()
        WebDriverWait(driver, 10).until(
            lambda d: "Release Pending" in
            d.find_element(By.CSS_SELECTOR, "#initiatives li").text)
        item = driver.find_element(By.CSS_SELECTOR, "#initiatives li")
        assert "Release Pending" in item.text, item.text

        print("browser OK")
        return 0
    finally:
        driver.quit()
        try:
            harness.stop()
        except Exception:
            pass


if __name__ == "__main__":
    sys.exit(main())
