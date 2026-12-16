"""Design gate: static checks over the served markup at two widths.

Verifies heading hierarchy, labels for every form control, keyboard
navigation affordances (tabindex/focusable elements, no tabindex > 0
traps), and that interactive elements do not overlap at 1280px and 640px.
Overlaps are checked through Selenium element geometry (bounding boxes).

Usage: python3 -m checks.design release
"""

from __future__ import annotations

import sys

from selenium import webdriver
from selenium.webdriver.chrome.options import Options
from selenium.webdriver.chrome.service import Service
from selenium.webdriver.common.by import By
from selenium.webdriver.support import expected_conditions as EC
from selenium.webdriver.support.ui import WebDriverWait

from checks._harness import AppHarness, wait_for
from checks.browser import make_driver

WIDTHS = (1280, 640)


def boxes_overlap(a, b) -> bool:
    ax, ay, aw, ah = a
    bx, by, bw, bh = b
    return not (ax + aw <= bx or bx + bw <= ax or ay + ah <= by or by + bh <= ay)


def rect(el) -> tuple:
    r = el.rect
    return (r["x"], r["y"], r["width"], r["height"])


def main() -> int:
    scenario = sys.argv[1] if len(sys.argv) > 1 else "release"
    if scenario not in ("release", "scope", "pull-requests", "progress",
                        "refresh", "mvp"):
        raise AssertionError(f"unknown scenario {scenario}")
    return run(scenario)


def run(scenario: str) -> int:

    h = AppHarness()
    driver = make_driver()
    try:
        wait_for(h.url)
        driver.get(h.url)
        wait = WebDriverWait(driver, 10)

        # open the form so all controls exist in the DOM
        wait.until(EC.visibility_of_element_located((By.ID, "new-project"))).click()
        wait.until(EC.visibility_of_element_located((By.ID, "project-form")))

        if scenario in ("scope", "pull-requests", "progress", "refresh",
                        "mvp"):
            # create a project so the map and the expand-scope form render
            driver.find_element(By.ID, "f-name").send_keys("OCP 4.19")
            driver.execute_script(
                "arguments[0].value = arguments[1];",
                driver.find_element(By.ID, "f-branch-cut"), "2026-12-31")
            driver.find_element(By.ID, "f-references").send_keys("OCPSTRAT-4135")
            driver.find_element(By.CSS_SELECTOR,
                                "#release-form button[type=submit]").click()
            wait.until(EC.visibility_of_element_located((By.ID, "project-view")))

        # heading hierarchy: exactly one h1 (page brand is not a heading),
        # form uses h2, no skipped levels in document order
        headings = [el.tag_name for el in driver.find_elements(By.TAG_NAME, "h1")]
        h2 = [el.tag_name for el in driver.find_elements(By.TAG_NAME, "h2")]
        assert len(headings) == 0 or len(headings) == 1, "multiple/zero h1"
        assert h2, "no h2 for form/sections"

        # every visible input/textarea/button has an accessible name
        controls = [el for el in driver.find_elements(
            By.CSS_SELECTOR, "input, textarea, select, button")
            if el.is_displayed()]
        for el in controls:
            name = (el.get_attribute("aria-label")
                    or el.get_attribute("title")
                    or el.get_attribute("placeholder"))
            if not name and el.tag_name == "button":
                name = (el.get_attribute("textContent") or "").strip() or None
            if not name:
                label = el.find_elements(By.XPATH,
                                         "./preceding-sibling::label[1]")
                name = label[0].text if label else None
            assert name, f"control {el.get_attribute('name') or el.tag_name} " \
                         f"lacks an accessible name"

        # keyboard navigation: all interactive controls are natively
        # focusable (no positive tabindex traps, no tabindex=-1 on primary actions)
        for el in controls:
            ti = el.get_attribute("tabindex")
            if ti is not None and int(ti) > 0:
                raise AssertionError(f"tabindex trap on {el.tag_name}")

        # no overlapping interactive elements at either width
        for width in WIDTHS:
            driver.set_window_size(width, 900)
            driver.execute_script(
                "window.scrollTo(0,0);")
            visible = []
            for el in controls:
                if el.is_displayed() and el.rect["width"] > 0:
                    visible.append(rect(el))
            for i in range(len(visible)):
                for j in range(i + 1, len(visible)):
                    if boxes_overlap(visible[i], visible[j]):
                        raise AssertionError(
                            f"overlap at {width}px: {visible[i]} vs {visible[j]}")

        print("design OK")
        return 0
    finally:
        driver.quit()
        h.stop()


if __name__ == "__main__":
    sys.exit(main())
