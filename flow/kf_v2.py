# State/mode keyframes through Flow's /image command (Flow UI of 2026-12-17), Nano Banana 3, 2K, thinking Medium, x1,
# the reference picture as an ingredient (as flow/kf_states.py did). Exec'd by run.py with `page` in scope.
# Env: JOBS = JSON {name: {"ref": png or list of png, "prompt": str}}; OUTDIR = where <name>.png goes; LOG = log.md; ONLY optional.
# The reference is uploaded under a content-addressed name (<base>_<sha8>.png) so a same-name asset is never picked.
import json, os, time, hashlib, shutil, re
import numpy as np
from PIL import Image
PROJECT = os.environ["FLOW_PROJECT_URL"]  # your Flow project, e.g. https://flow.google.com/project/<id>
TILE = "main img[alt=\"Tile displaying a user's image\"]"
J = json.load(open(os.environ['JOBS'])); OUT = os.environ['OUTDIR']; LOG = os.environ['LOG']
UP = os.path.join(OUT, '_upload'); os.makedirs(UP, exist_ok=True)
only = os.environ.get('ONLY')
names = [n for n in J if not os.path.exists(os.path.join(OUT, n + '.png'))]
if only: names = [n for n in names if n in only.split(',')]

def upname(path):
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()[:8]
    dst = os.path.join(UP, f"{os.path.basename(path)[:-4]}_{h}.png")
    if not os.path.exists(dst): shutil.copyfile(path, dst)
    return dst

def tiles():
    # Generated image tiles of the grid, newest first: (src, caption). Uploaded pictures carry their file name as
    # caption and are skipped.
    out = []
    for src, cap in page.locator(TILE).evaluate_all("""els=>els.map(e=>{const p=e.closest('flow-grid-tile-container'); return [e.src, p ? p.textContent.trim() : '']})"""):
        if src and not src.startswith('data:') and not cap.endswith('.png'): out.append((src, cap))
    return out

def image_mode():
    if page.get_by_role("button", name="Remove command").count():
        page.get_by_role("button", name="Remove command").click(); page.wait_for_timeout(800)
    if page.get_by_role("button", name="Clear prompt").count():
        page.get_by_role("button", name="Clear prompt").click(); page.wait_for_timeout(800)
    page.locator('[aria-label="Describe your goal, @ to add media, / for direct prompting"]').click()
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

def download(src, path):
    # The grid tile's own Download button saves the original (2K) picture. Found from the image upward, as tiles().
    img = page.locator(f'flow-grid-tile-container img[src="{src}"]')
    if img.count() != 1: raise RuntimeError('tile picture found %d times' % img.count())
    with page.expect_download(timeout=180000) as d:
        cap = img.evaluate("""e=>{const p=e.closest('flow-grid-tile-container');
                                if(!p || p.querySelectorAll('img[alt^="Tile displaying"]').length!==1) throw new Error('no single-picture tile');
                                const b=[...p.querySelectorAll('button')].find(b=>b.getAttribute('aria-label')==='Download'||b.textContent.trim()==='download');
                                if(!b) throw new Error('no download button in tile: '+p.textContent.slice(0,80));
                                b.click(); return p.textContent}""")
    print('downloaded tile:', cap[-60:], flush=True)
    d.value.save_as(path)
    if os.path.getsize(path) == 0: os.remove(path); raise RuntimeError('empty download')

page.goto(PROJECT); page.wait_for_timeout(4000)
base = lambda src: src.split('=')[0]
# Every tile seen or downloaded in this run, and the hashes of every picture already in OUT: a tile that comes back
# (a late-rendered older tile) is never taken as a new picture.
seen = {base(t[0]) for t in tiles()}
done_hashes = {hashlib.sha256(open(os.path.join(OUT, f), 'rb').read()).hexdigest() for f in os.listdir(OUT) if f.endswith('.png')}
for n in names:
    c = J[n]; t0 = time.time()
    try:
        srcs = c['ref'] if isinstance(c['ref'], list) else [c['ref']]
        refs = [upname(q) for q in srcs]
        page.goto(PROJECT); page.wait_for_timeout(4000)
        seen |= {base(t[0]) for t in tiles()}
        image_mode()
        for q in refs: add_ref(q); page.wait_for_timeout(3000)
        page.locator('[aria-label="Describe the image"]').click()
        page.keyboard.insert_text(c['prompt']); page.wait_for_timeout(600)
        page.get_by_role("button", name="Start generation").click()
        page.wait_for_timeout(20000)
        while True:
            page.goto(PROJECT); page.wait_for_timeout(5000)
            new = [t for t in tiles() if base(t[0]) not in seen]
            if new: break
            page.wait_for_timeout(5000)
            if time.time() - t0 > 400: raise RuntimeError('no new image after 400 s')
        dst = os.path.join(OUT, n + '.png')
        print('new tile:', new[0][1], flush=True)
        download(new[0][0], dst)
        seen.add(base(new[0][0]))
        h = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
        if h in done_hashes:
            os.replace(dst, dst[:-4] + '.suspect.png'); raise RuntimeError('download equals an earlier picture')
        done_hashes.add(h)
        im = Image.open(dst)
        a = np.asarray(im.convert('RGBA'))[..., 3]
        if h in {hashlib.sha256(open(q, 'rb').read()).hexdigest() for q in refs}:
            os.replace(dst, dst[:-4] + '.suspect.png'); raise RuntimeError('download is the reference itself')
        with open(LOG, 'a') as f:
            f.write(f"{n}.png | Nano Banana 3 (Flow /image, 2K, x1, thinking medium) | text + {' + '.join(os.path.basename(q) for q in srcs)} ingredient | {int(time.time()-t0)}s\n")
        print('done', n, int(time.time() - t0), im.size, im.mode, 'transparent share %.2f' % float((a < 16).mean()), flush=True)
    except Exception as ex:
        print('FAIL', n, repr(ex)[:300], flush=True)
        page.screenshot(path=os.path.join(UP, n + '_fail.png'))
    page.goto(PROJECT); page.wait_for_timeout(3000)
print('ALL_DONE', flush=True)
