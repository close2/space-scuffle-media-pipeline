#!/usr/bin/env python3
"""Run a Playwright snippet against the Flow tab of the owner's debug Chrome (CDP on :9222).

Usage: .venv/bin/python run.py <snippet.py | -> [--shot out.png]
The snippet runs with `page`, `context` and `browser` in scope (sync API).
"""
import sys
from playwright.sync_api import sync_playwright

src = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1]).read()
shot = sys.argv[sys.argv.index("--shot") + 1] if "--shot" in sys.argv else None
with sync_playwright() as p:
    browser = p.chromium.connect_over_cdp("http://localhost:9222")
    context = browser.contexts[0]
    pages = [pg for pg in context.pages if "flow.google.com" in pg.url] or context.pages
    page = pages[0]
    try:
        exec(src, {"page": page, "context": context, "browser": browser})
    except Exception:
        import traceback; traceback.print_exc(); raise
    finally:
        if shot and not page.is_closed():
            page.screenshot(path=shot)
            print("shot", shot)
