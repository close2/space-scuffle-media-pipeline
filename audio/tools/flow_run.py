#!/usr/bin/env python3
"""Run a Playwright snippet in a tab of its own in the owner's debug Chrome (CDP on :9222).

Usage: audio-venv/bin/python flow_run.py <snippet.py | -> [--shot out.png] [--url URL]
In scope of the snippet: `page`, `context`, `browser`. The first page is --url, else $FLOW_PROJECT_URL, else Flow's home.

Other agents share the Chrome, and their driver takes the FIRST Flow tab it finds, also one of ours. So `own_tab` holds
their lock file (and waits for the media-watch pid lock) while the tab exists, and closes the tab before it lets go.
`no_defaults` keeps Playwright from changing the download folder of the whole Chrome under the other agents.
"""
import contextlib
import fcntl
import os
import signal
import sys
import time
import traceback

from playwright.sync_api import Error, sync_playwright

LOCK = "/home/cl/scratch/blender/kit/.flow.lock"
HOME = "https://flow.google.com/"
WATCH = "/home/cl/scratch/media-watch/lock"


def watcher_active():
    try:
        os.kill(int(open(WATCH).read().strip()), 0)
        return True
    except (OSError, ValueError):
        return False


@contextlib.contextmanager
def own_tab(playwright, url):
    with open(LOCK, "a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        while watcher_active():
            time.sleep(10)
        browser = playwright.chromium.connect_over_cdp("http://localhost:9222", no_defaults=True)
        page = browser.contexts[0].new_page()
        try:
            for attempt in range(6):
                try:
                    page.goto(url, wait_until="domcontentloaded", timeout=60000)
                    break
                except Error:  # this machine's network drops out for a minute at times
                    if attempt == 5:
                        raise
                    time.sleep(20)
            yield page
        finally:
            page.close()
            browser.close()  # only ends this CDP connection


if __name__ == "__main__":
    arg = lambda k, d=None: sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
    src = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1]).read()
    signal.signal(signal.SIGTERM, lambda *_: sys.exit(143))  # `timeout` and `kill` still close the tab
    try:
        with sync_playwright() as p, own_tab(p, arg("--url", os.environ.get("FLOW_PROJECT_URL", HOME))) as page:
            try:
                exec(src, {"page": page, "context": page.context, "browser": page.context.browser})
            finally:
                if arg("--shot"):
                    page.screenshot(path=arg("--shot"))
    except Exception as ex:
        traceback.print_exc()
        print("FAIL: snippet or Chrome/Flow:", repr(ex)[:300], flush=True)
        sys.exit(1)
