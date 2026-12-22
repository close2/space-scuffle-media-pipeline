# Clips through Flow's /animate command (the Flow UI of 2026-12-17: agent chat box, "/" for direct prompting).
# Omni 1.2 Flash, 16:9, 720p, 4 s, x1 (12 credits). Exec'd by run.py with `page` in scope.
# Env: JOBS = JSON file {stem: {"start": png, "end": png or null, "prompt": str, "mode": "animate" (default) or "video"}};
#      no "end" = start picture only; "video" = Flow's /video command with the start picture as an ingredient; OUTDIR = where <stem>.mp4 goes;
#      LOG = log.md to append to; ONLY = comma list (optional). Skips stems whose mp4 exists.
# Frames are uploaded under content-addressed names (<base>_<sha8>.png) so a same-name asset is never picked.
import json, os, time, hashlib, shutil, re, subprocess
import numpy as np
from PIL import Image
PROJECT = os.environ["FLOW_PROJECT_URL"]  # your Flow project, e.g. https://flow.google.com/project/<id>
J = json.load(open(os.environ['JOBS'])); OUT = os.environ['OUTDIR']; LOG = os.environ['LOG']
UP = os.path.join(OUT, '_upload'); os.makedirs(UP, exist_ok=True)
only = os.environ.get('ONLY')
names = [n for n in J if not os.path.exists(os.path.join(OUT, n + '.mp4'))]
if only: names = [n for n in names if n in only.split(',')]

def upname(path):
    h = hashlib.sha256(open(path, 'rb').read()).hexdigest()[:8]
    base = os.path.basename(path)[:-4]
    dst = os.path.join(UP, f"{base}_{h}.png")
    if not os.path.exists(dst): shutil.copyfile(path, dst)
    return dst

def thumbs():
    return [s.split('=')[0] for s in page.locator('img[alt="Generated video thumbnail"]').evaluate_all(
        "els=>els.map(e=>e.getAttribute('src')||'')") if s]

def pick(slot, path):
    fn = os.path.basename(path)
    page.get_by_role("button", name=slot, exact=True).click(); page.wait_for_timeout(1500)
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

def command_mode(cmd):
    if page.get_by_role("button", name="Remove command").count():
        page.get_by_role("button", name="Remove command").click(); page.wait_for_timeout(800)
    if page.get_by_role("button", name="Clear prompt").count():
        page.get_by_role("button", name="Clear prompt").click(); page.wait_for_timeout(800)
    page.locator('[aria-label="Describe your goal, @ to add media, / for direct prompting"]').click()
    page.wait_for_timeout(400); page.keyboard.type("/"); page.wait_for_timeout(1500)
    page.get_by_text("/" + cmd, exact=True).click(); page.wait_for_timeout(1500)
    st = page.locator('button[aria-label="Settings trigger"]:visible')
    s = st.inner_text().replace('\n', ' ')
    if not ('Omni 1.2 Flash' in s and '4s' in s and 'x1' in s): raise RuntimeError('settings: ' + s)
    st.click(); page.wait_for_timeout(1200)
    ov = page.locator('.cdk-overlay-container')
    ov.get_by_text("720p", exact=True).click(); page.wait_for_timeout(500)
    txt = ov.inner_text()
    page.keyboard.press("Escape"); page.wait_for_timeout(600)
    if 'Generating will use 12 credits' not in txt: raise RuntimeError('cost not 12: ' + txt[-120:])

def add_ingredient(path):
    pick("Add ingredients to the prompt box", path)

def first_frame_diff(mp4, png):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', 'select=eq(n\\,0),scale=160:90', '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    f0 = np.frombuffer(raw, np.uint8).reshape(90, 160, 3).astype(float)
    kf = np.asarray(Image.open(png).convert('RGB').resize((160, 90)), float)
    return float(np.abs(f0 - kf).mean())

page.goto(PROJECT); page.wait_for_timeout(4000)
# Every video tile seen in this run and the hashes of every clip already in OUT: a late-rendered older tile is never
# taken as the new clip (a keyframe run of 2026-12-17 shifted names that way).
seen = set(thumbs())
done_hashes = {hashlib.sha256(open(os.path.join(OUT, f), 'rb').read()).hexdigest() for f in os.listdir(OUT) if f.endswith('.mp4')}
for n in names:
    c = J[n]; t0 = time.time()
    try:
        mode = c.get('mode', 'animate')
        s_up, e_up = upname(c['start']), upname(c['end']) if c.get('end') else None
        command_mode(mode)
        seen |= set(thumbs())
        if mode == 'video': add_ingredient(s_up)
        else:
            pick("Start", s_up)
            if e_up: pick("End", e_up)
        page.locator('[aria-label="Describe the video"]').click()
        page.keyboard.insert_text(c['prompt']); page.wait_for_timeout(600)
        page.get_by_role("button", name="Start generation").click()
        page.wait_for_timeout(4000)
        page.screenshot(path=os.path.join(UP, n + '_submitted.png'))
        while True:
            page.wait_for_timeout(10000)
            now = thumbs()
            fresh = [t for t in now if t not in seen]
            if fresh: break
            if page.get_by_text('Something went wrong. Please try again.').count(): raise RuntimeError('Flow refused the request: something went wrong')
            if time.time() - t0 > 900: raise RuntimeError("no new video after 900 s")
        page.wait_for_timeout(6000)
        if len(fresh) > 1: raise RuntimeError('%d new video tiles, cannot tell which is this clip' % len(fresh))
        now = fresh; seen.add(now[0])
        page.locator(f'img[alt="Generated video thumbnail"][src^="{now[0]}"]').first.click(); page.wait_for_timeout(3000)
        page.get_by_role("button", name="Download media").click(); page.wait_for_timeout(1000)
        dst = os.path.join(OUT, n + '.mp4')
        with page.expect_download(timeout=180000) as d:
            page.get_by_role("menuitem", name="720p Original size").click()
        d.value.save_as(dst)
        if os.path.getsize(dst) == 0: os.remove(dst); raise RuntimeError('empty download')
        h = hashlib.sha256(open(dst, 'rb').read()).hexdigest()
        if h in done_hashes:
            os.replace(dst, dst[:-4] + '.suspect.mp4'); raise RuntimeError('download equals an earlier clip')
        done_hashes.add(h)
        diff = first_frame_diff(dst, c['start'])
        if diff > 8 and mode != 'video':  # an ingredient does not pin the first frame
            os.replace(dst, dst[:-4] + '.suspect.mp4'); raise RuntimeError('download does not start on the start picture (%.1f)' % diff)
        kn = lambda q: 'grey/' + os.path.basename(q)[:-4].removesuffix('_grey') + '.png'
        if mode == 'video': se = kn(c['start']) + ' ingredient'
        elif not c.get('end'): se = kn(c['start']) + ' start only'
        else: se = kn(c['start']) + ' start+end' if c['start'] == c['end'] else kn(c['start']) + ' start, ' + kn(c['end']) + ' end'
        with open(LOG, 'a') as f:
            f.write(f"{n}.mp4 | Omni 1.2 Flash (Flow /{mode}, 720p, 4s, x1, 12 credits) | {se} | {int(time.time()-t0)}s | {now[0]}\n")
        print('done', n, int(time.time() - t0), flush=True)
    except Exception as ex:
        print('FAIL', n, repr(ex)[:300], flush=True)
        page.screenshot(path=os.path.join(UP, n + '_fail.png'))
    page.goto(PROJECT); page.wait_for_timeout(3000)
print('ALL_DONE', flush=True)
