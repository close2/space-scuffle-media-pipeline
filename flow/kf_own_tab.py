# kf_v2.py for audio/tools/flow_run.py: the same jobs, files, log lines, checks and output words, but in a tab of its own,
# without browser downloads, and with the result found by its chat page and prompt instead of "the newest tile".
# Run: FLOW_PROJECT_URL=... JOBS=... OUTDIR=... LOG=... [ONLY=a,b] <audio-venv python> audio/tools/flow_run.py flow/kf_own_tab.py
# (flow_run.py takes the kit's Flow lock itself: never wrap it in flock). Exec'd with `page` in scope.
# Flow's /image command (UI of 2026-12-17), Nano Banana 3, 2K, thinking Medium, x1, the reference pictures as ingredients.
# Env: JOBS = JSON {name: {"ref": png or list of png, "prompt": str}}; OUTDIR = where <name>.png goes; LOG = log.md; ONLY optional.
# The reference is uploaded under a content-addressed name (<base>_<sha8>.png) so a same-name asset is never picked.
import json, os, time, hashlib, shutil, re, subprocess
import numpy as np
from PIL import Image
PROJECT = os.environ["FLOW_PROJECT_URL"].rstrip('/')  # your Flow project, e.g. https://flow.google.com/project/<id>
J = json.load(open(os.environ['JOBS'])); OUT = os.environ['OUTDIR']; LOG = os.environ['LOG']
UP = os.path.join(OUT, '_upload'); os.makedirs(UP, exist_ok=True)
only = os.environ.get('ONLY')
names = [n for n in J if not os.path.exists(os.path.join(OUT, n + '.png'))]
if only: names = [n for n in names if n in only.split(',')]
GOAL = '[aria-label="Describe your goal, @ to add media, / for direct prompting"]'
CHAT = re.compile(r"/chat/[0-9a-f]{8}-[0-9a-f-]{27}")
squeeze = lambda s: " ".join(s.split())
sha = lambda path: hashlib.sha256(open(path, 'rb').read()).hexdigest()

def upname(path):
    dst = os.path.join(UP, f"{os.path.basename(path)[:-4]}_{sha(path)[:8]}.png")
    if not os.path.exists(dst): shutil.copyfile(path, dst)
    return dst

def open_page(url, ready):
    # Loads a page and waits for its content; this machine's network drops out for a minute at times.
    for attempt in range(4):
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=60000)
            page.locator(ready).first.wait_for(timeout=60000)
            page.wait_for_timeout(3000)
            return
        except Exception:
            if attempt == 3: raise
            time.sleep(15)

def image_mode():
    if page.get_by_role("button", name="Remove command").count():
        page.get_by_role("button", name="Remove command").click(); page.wait_for_timeout(800)
    if page.get_by_role("button", name="Clear prompt").count():
        page.get_by_role("button", name="Clear prompt").click(); page.wait_for_timeout(800)
    page.locator(GOAL).click()
    page.wait_for_timeout(400); page.keyboard.type("/"); page.wait_for_timeout(1500)
    page.get_by_text("/image", exact=True).click(); page.wait_for_timeout(1500)
    st = page.locator('button[aria-label="Settings trigger"]:visible')
    if 'Nano Banana 3' not in st.inner_text() or 'crop_16_9' not in st.inner_text(): raise RuntimeError('model: ' + st.inner_text())
    st.click(); page.wait_for_timeout(1200)
    ov = page.locator('.cdk-overlay-container')
    ov.get_by_text("2k", exact=True).click(); page.wait_for_timeout(300)
    ov.get_by_text("Medium", exact=True).click(); page.wait_for_timeout(300)
    ov.get_by_text("x1", exact=True).click(); page.wait_for_timeout(300)
    txt = ov.inner_text()
    page.keyboard.press("Escape"); page.wait_for_timeout(600)
    if 'Generating will use 0 credits' not in txt: print('note: cost line:', txt[-60:], flush=True)

def add_ref(path):
    fn = os.path.basename(path)
    page.get_by_role("button", name="Add ingredients to the prompt box").click(); page.wait_for_timeout(1800)
    page.get_by_role("textbox", name="Search assets").fill(fn[:-4]); page.wait_for_timeout(2500)
    opt = page.get_by_role("option", name=re.compile("^" + re.escape(fn) + "( Image)?$"))
    if opt.count() == 0:
        with page.expect_file_chooser() as fc:
            page.get_by_role("button", name="Upload media").click()
        fc.value.set_files(path)
        t0 = time.time()
        while opt.count() == 0:
            if time.time() - t0 > 180: raise RuntimeError("upload of %s did not finish" % fn)
            page.wait_for_timeout(2000)
    opt.first.click(); page.wait_for_timeout(1500)
    if page.get_by_role("button", name="Add to prompt").count():
        page.get_by_role("button", name="Add to prompt").click(); page.wait_for_timeout(1500)

def chats():
    # The addresses of the chat list on the left, newest first. Flow makes one chat per generation. The heading of the
    # list links to the newest chat too, hence dict.fromkeys.
    found = [CHAT.search(h or '') for h in page.locator('flow-agent-session-nav-list a').evaluate_all("e=>e.map(x=>x.getAttribute('href'))")]
    return list(dict.fromkeys(PROJECT + m.group(0) for m in found if m))

def newest_chat():
    # The list comes several seconds after the page. Without it no result could be told apart, so an empty list counts
    # only in a project without pictures.
    t0 = time.time()
    while not chats():
        if time.time() - t0 > 60:
            if page.locator('flow-grid-tile-container').count(): raise RuntimeError('the chat list did not load')
            return None
        page.wait_for_timeout(1000)
    page.wait_for_timeout(1500)
    return chats()[0]

def has_picture(chat):
    return page.locator(f'flow-agent-session-nav-list a[href$="{chat[len(PROJECT):]}"] flow-agent-session-thumbnail img[src*="/asb/"]').count() > 0

def started_chat(newest, t0):
    # The chat of the generation just started: the one that appears ABOVE the chat that was newest before the submit.
    # Older chats that the page draws late come in below it, so an earlier run of the same prompt is never taken.
    # The entry shows up at once, but Flow drops the whole generation when the page is left in the first seconds. So the
    # page stays for 20 s, and the chat counts only when its entry has a picture.
    page.wait_for_timeout(20000)
    while True:
        now = chats()
        fresh = now[:now.index(newest)] if newest in now else now if newest is None else []
        if len(fresh) > 1: raise RuntimeError('%d new chats, cannot tell which is this job' % len(fresh))
        if fresh and has_picture(fresh[0]): return fresh[0]
        if 'reached your usage limit' in page.inner_text('body'): raise RuntimeError('Flow usage limit reached: stop using Flow')
        if time.time() - t0 > 400: raise RuntimeError('no new image after 400 s')
        open_page(PROJECT, GOAL)
        page.wait_for_timeout(12000)  # the chat list comes 6 to 9 s after the page

GALLERY = 'flow-chat-media-gallery flow-image-tile img'

def wait_picture(prompt, t0):
    # The finished picture of the open chat page, after checking that the page shows this job's prompt.
    while True:
        srcs = [s for s in page.locator(GALLERY).evaluate_all("e=>e.map(x=>x.src)") if s and not s.startswith('data:')]
        if srcs: break
        if 'reached your usage limit' in page.inner_text('body'): raise RuntimeError('Flow usage limit reached: stop using Flow')
        if time.time() - t0 > 400: raise RuntimeError('no new image after 400 s')
        page.wait_for_timeout(3000)
    shown = [squeeze(s) for s in page.locator('flow-chat-request-bubble .prompt-text').evaluate_all("e=>e.map(x=>x.textContent)")]
    if shown != [squeeze(prompt)]: raise RuntimeError('chat page shows another prompt: %r' % [s[:60] for s in shown])
    if len(srcs) != 1: raise RuntimeError('%d pictures in the chat' % len(srcs))
    return srcs[0]

# Lets the page fetch the original for its Download button, but swallows the save: the download folder is one setting for
# the whole shared Chrome, so parallel clients would lose each other's files.
SWALLOW = """()=>{ if(window.__noSave) return; window.__noSave=true; const c=HTMLAnchorElement.prototype.click;
  HTMLAnchorElement.prototype.click=function(){ if(this.download||/^(blob|data):/.test(this.href)) return; return c.call(this) } }"""

def save_original(src, path):
    # The address of a picture on the page serves a smaller re-encoded copy, whatever size is asked for; only the
    # signed address behind the Download button of its grid tile gives the original.
    base = src.split('=')[0]
    open_page(PROJECT, GOAL)
    img = page.locator(f'flow-grid-tile-container img[src^="{base}"]')
    img.first.wait_for(timeout=60000)
    if img.count() != 1: raise RuntimeError('tile picture found %d times' % img.count())
    page.evaluate(SWALLOW)
    with page.expect_response(lambda r: r.url.startswith('https://flow-content.google/image/'), timeout=180000) as got:
        cap = img.evaluate("""e=>{const p=e.closest('flow-grid-tile-container');
                                if(!p || p.querySelectorAll('img[alt^="Tile displaying"]').length!==1) throw new Error('no single-picture tile');
                                const b=[...p.querySelectorAll('button')].find(b=>b.getAttribute('aria-label')==='Download'||b.textContent.trim()==='download');
                                if(!b) throw new Error('no download button in tile: '+p.textContent.slice(0,80));
                                b.click(); return p.textContent}""")
    print('downloaded tile:', cap[-60:], flush=True)
    subprocess.run(['curl', '-sSf', '--retry', '4', '--retry-all-errors', '-m', '180', '-o', path, got.value.url], check=True)
    if os.path.getsize(path) == 0: os.remove(path); raise RuntimeError('empty download')

done_hashes = {sha(os.path.join(OUT, f)) for f in os.listdir(OUT) if f.endswith('.png')}
for n in names:
    c = J[n]; t0 = time.time()
    try:
        srcs = c['ref'] if isinstance(c['ref'], list) else [c['ref']]
        refs = [upname(q) for q in srcs]
        open_page(PROJECT, GOAL)
        newest = newest_chat()
        image_mode()
        for q in refs: add_ref(q); page.wait_for_timeout(3000)
        page.locator('[aria-label="Describe the image"]').click()
        page.keyboard.insert_text(c['prompt']); page.wait_for_timeout(600)
        page.get_by_role("button", name="Start generation").click()
        chat = started_chat(newest, t0)
        print('chat page:', chat, flush=True)
        open_page(chat, 'flow-chat-request-bubble .prompt-text')
        src = wait_picture(c['prompt'], t0)
        dst = os.path.join(OUT, n + '.png')
        save_original(src, dst)
        h = sha(dst)
        if h in done_hashes:
            os.replace(dst, dst[:-4] + '.suspect.png'); raise RuntimeError('download equals an earlier picture')
        done_hashes.add(h)
        if h in {sha(q) for q in refs}:
            os.replace(dst, dst[:-4] + '.suspect.png'); raise RuntimeError('download is the reference itself')
        im = Image.open(dst)
        a = np.asarray(im.convert('RGBA'))[..., 3]
        with open(LOG, 'a') as f:
            f.write(f"{n}.png | Nano Banana 3 (Flow /image, 2K, x1, thinking medium) | text + {' + '.join(os.path.basename(q) for q in srcs)} ingredient | {int(time.time()-t0)}s\n")
        print('done', n, int(time.time() - t0), im.size, im.mode, 'transparent share %.2f' % float((a < 16).mean()), flush=True)
    except Exception as ex:
        print('FAIL', n, repr(ex)[:300], flush=True)
        try: page.screenshot(path=os.path.join(UP, n + '_fail.png'))
        except Exception as shot: print('no screenshot:', repr(shot)[:100], flush=True)
print('ALL_DONE', flush=True)
