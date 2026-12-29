#!/usr/bin/env python3
"""Generate short Flow videos only for their audio track, at the cheapest settings (/video, 360p, 3 s, x1: 3 credits).

Usage: audio-venv/bin/python flow_sound.py <jobs.json> [name ...]
jobs.json maps a name to a prompt. Results: audio-cache/flow/raw/<name>.mp4 and .wav (48 kHz float, as delivered), one
line per started generation in audio-cache/flow/ledger.tsv. Existing results are skipped. One generation at a time, in a tab
of its own under the shared Flow lock (flow_run.py) and in a Flow project of its own (audio-cache/flow/project.txt).
Stops at BUDGET credits over all runs.
"""
import json
import os
import subprocess
import sys
import time

from playwright.sync_api import Error, sync_playwright

from flow_run import own_tab

ROOT = "/home/cl/scratch/audio-cache/flow/"
RAW = ROOT + "raw/"
LEDGER = ROOT + "ledger.tsv"
BUDGET = 400
COST = 3
BATCH = 8  # clips per hold of the shared lock, about 7 minutes
GOAL = '[aria-label="Describe your goal, @ to add media, / for direct prompting"]'
THUMB = 'img[alt="Generated video thumbnail"]'


def spent():
    return sum(int(l.split("\t")[2]) for l in open(LEDGER)) if os.path.exists(LEDGER) else 0


def thumbs(page):
    """Addresses of the video tiles, newest first; empty while the page moves on to the new chat after a submit."""
    try:
        return tiles(page)
    except Error:
        return []


def tiles(page):
    return [s.split("=")[0] for s in page.locator(THUMB).evaluate_all("e=>e.map(x=>x.getAttribute('src')||'')") if s]


def prepare(page):
    """Selects /video with the cheapest settings and raises when the shown price differs from COST."""
    for name in ("Remove command", "Clear prompt"):
        if page.get_by_role("button", name=name).count():
            page.get_by_role("button", name=name).first.click()
            page.wait_for_timeout(800)
    page.locator(GOAL).click()
    page.keyboard.type("/")
    page.wait_for_timeout(1500)
    page.get_by_text("/video", exact=True).click()
    page.wait_for_timeout(1500)
    page.locator('button[aria-label="Settings trigger"]:visible').click()
    page.wait_for_timeout(1200)
    overlay = page.locator(".cdk-overlay-container")
    overlay.get_by_text("360p", exact=True).click()
    page.wait_for_timeout(400)
    overlay.locator('input[aria-label="Length"]').focus()
    page.keyboard.press("Home")
    overlay.get_by_text("x1", exact=True).click()
    page.wait_for_timeout(900)
    text = overlay.inner_text()
    page.keyboard.press("Escape")
    page.wait_for_timeout(600)
    if f"Generating will use {COST} credits" not in text or "Omni 1.2 Flash" not in text:
        raise RuntimeError("unexpected settings or price: " + text.replace("\n", " | "))


def save_open_video(page, path):
    """Fetches the opened clip by its signed address. Never uses a browser download: the download folder is one setting
    for the whole shared Chrome, so clients that download at the same time lose each other's files."""
    video = page.locator('video[src^="https://flow-content.google/video/"]')
    video.first.wait_for(state="attached", timeout=60000)
    url = video.first.get_attribute("src")
    subprocess.run(["curl", "-sSfL", "-m", "120", "-o", path, url], check=True)


def collect(page, project, jobs, known, wanted):
    """Opens the newest tiles not opened before and saves each clip under the name whose prompt its page shows.
    The prompt is the only safe key: Flow draws older tiles late, so "a new tile" may be an old clip. Returns when
    `wanted` is saved, or when every tile was looked at."""
    for tile in thumbs(page):
        if tile in known or os.path.exists(RAW + wanted + ".wav"):
            continue
        page.locator(f'{THUMB}[src^="{tile}"]').first.click()
        page.wait_for_url("**/edit/**", timeout=30000)
        page.wait_for_timeout(3000)
        text = " ".join(page.locator("body").inner_text().split())
        name = next((n for n, prompt in jobs.items() if " ".join(prompt.split()) in text), None)
        known[tile] = name
        if name and not os.path.exists(RAW + name + ".wav"):
            save_open_video(page, RAW + name + ".mp4")
            subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", RAW + name + ".mp4", "-vn", "-c:a", "pcm_f32le",
                            "-ar", "48000", RAW + name + ".wav"], check=True)
            print("saved", name, "; spent", spent(), flush=True)
        open_project(page, project)


def open_project(page, project):
    page.goto(project, wait_until="domcontentloaded", timeout=90000)
    page.locator(GOAL).wait_for(timeout=90000)
    page.wait_for_timeout(5000)


def generate(page, project, jobs, name, known):
    prepare(page)
    page.locator('[aria-label="Describe the video"]').click()
    page.keyboard.insert_text(jobs[name])
    page.wait_for_timeout(600)
    page.get_by_role("button", name="Start generation").click()
    with open(LEDGER, "a") as f:
        f.write(f"{time.strftime('%F %T')}\t{name}\t{COST}\t{jobs[name]}\n")
    start = time.time()
    page.wait_for_timeout(25000)
    while not os.path.exists(RAW + name + ".wav"):
        if time.time() - start > 400:
            raise RuntimeError("no video after 400 s")
        open_project(page, project)
        body = page.locator("body").inner_text(timeout=10000)
        for bad in ("Something went wrong", "usage limit", "reached your limit"):
            if bad.lower() in body.lower():
                raise RuntimeError("Flow says: " + bad)
        collect(page, project, jobs, known, name)


def paid():
    return {l.split("\t")[1] for l in open(LEDGER)} if os.path.exists(LEDGER) else set()


def main():
    os.makedirs(RAW, exist_ok=True)
    jobs = json.load(open(sys.argv[1]))
    project = open(ROOT + "project.txt").read().strip().split("/chat")[0]
    failures = 0
    todo = [n for n in sys.argv[2:] or jobs if not os.path.exists(RAW + n + ".wav")]
    known = {}
    with sync_playwright() as p:
        while todo and failures < 3 and spent() + COST <= BUDGET:
            with own_tab(p, project) as page:
                for name in todo[:BATCH]:
                    try:
                        open_project(page, project)
                        if name in paid():  # started in an earlier run
                            collect(page, project, jobs, known, name)
                        if not os.path.exists(RAW + name + ".wav"):
                            generate(page, project, jobs, name, known)
                        failures = 0
                    except Exception as ex:
                        failures += 1
                        print("FAIL", name, repr(ex)[:300], flush=True)
                        page.screenshot(path=ROOT + "fail_" + name + ".png")
                    todo.remove(name)
                    if failures >= 3 or spent() + COST > BUDGET:
                        break
            time.sleep(5)  # the other agents' turn
    print("not made:", todo or "none; spent", spent())
    print("ALL_DONE", flush=True)


if __name__ == "__main__":
    main()
