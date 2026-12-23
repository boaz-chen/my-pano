"""Run against generated files or the live Pages site using Chromium."""
import json
import sys
from urllib.request import urlopen

from playwright.sync_api import sync_playwright

from generate import GROUPS


def verify(base):
    def read(path):
        with urlopen(base + path, timeout=20) as response:
            return json.load(response)

    schedule = read("schedule.json")
    sessions = schedule["sessions"]
    assert sessions and len(sessions) == sum(len(d["sessions"]) for d in schedule["days"])
    assert all(s["group_id"] in {*GROUPS, "all"} for s in sessions)
    with sync_playwright() as pw:
        browser = pw.chromium.launch()
        page = browser.new_page(viewport={"width": 390, "height": 844})
        page.goto(base)
        assert page.locator("article").count() == len(sessions)
        for key in GROUPS:
            path = f"groups/{key}/"
            feed = read(f"groups/{key}.json")
            expected = [s for s in sessions if s["group_id"] in {key, "all"}]
            assert feed["sessions"] == expected
            page.locator(f'nav a[href="/{path}"]').click()
            page.wait_for_url(base + path)
            assert page.locator("article").count() == len(expected)
            assert page.locator("article.next").count() == int(any(
                page.evaluate("s => Date.parse(s) > Date.now()", s["starts_at"]) for s in expected))
            assert page.evaluate("document.documentElement.scrollWidth <= innerWidth")
            page.goto(base, wait_until="commit")
            page.wait_for_url(base + path, timeout=8000)
        page.goto(base + "groups/amakim/")
        assert page.url == base + "groups/amakim/"
        page.locator('nav a[href="/?all"]').click()
        page.goto(base)
        assert page.url == base
        browser.close()
    print(f"Verified {len(sessions)} sessions and {len(GROUPS)} group pages")


if __name__ == "__main__":
    verify(sys.argv[1])
