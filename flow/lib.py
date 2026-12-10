"""Helpers for driving Flow; exec'd inside run.py snippets (page in scope)."""
import json, time

PROJECT = __import__("os").environ["FLOW_PROJECT_URL"]  # your Flow project, e.g. https://flow.google.com/project/<id>
TILE = "main img[alt=\"Tile displaying a user's image\"]"
OUT = "/home/cl/scratch/video-qa/pilot_v4_alpha/"


def grid(page):
    if page.url.rstrip("/") != PROJECT:
        page.goto(PROJECT)
    page.wait_for_selector("text=What do you want to create?", timeout=30000) if False else page.wait_for_timeout(2500)


def tiles(page, sel=TILE):
    return page.locator(sel).evaluate_all("els=>els.map(e=>e.src)")


def submit(page, prompt):
    tb = page.get_by_role("textbox", name="What do you want to create?")
    tb.click()
    page.keyboard.press("Control+A")
    page.keyboard.press("Delete")
    page.keyboard.insert_text(prompt)
    page.wait_for_timeout(400)
    page.get_by_role("button", name="Start generation").click()


def wait_new(page, before, sel=TILE, timeout=240):
    t0 = time.time()
    while time.time() - t0 < timeout:
        page.wait_for_timeout(5000)
        now = tiles(page, sel)
        new = [s for s in now if s and s not in before and not s.startswith("data:")]
        if new:
            return new[0]
    raise RuntimeError("no new tile after %ss" % timeout)


def open_and_download(page, src, path, item="2K Original size (2K)"):
    page.locator(f'main img[src="{src}"]').first.click()
    page.wait_for_timeout(2500)
    page.get_by_role("button", name="Download media").click()
    page.wait_for_timeout(1000)
    with page.expect_download(timeout=180000) as d:
        page.get_by_role("menuitem", name=item).click()
    d.value.save_as(path)
    import os as _os
    if _os.path.getsize(path) == 0:
        _os.remove(path); raise RuntimeError('empty download ' + path)
    page.goto(PROJECT)
    page.wait_for_timeout(2500)
    return path
