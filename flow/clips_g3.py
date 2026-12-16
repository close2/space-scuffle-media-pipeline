# g3 clips: Omni 1.2 Flash, Frames, 720p, 4s; the state's grey keyframe as start and end. Skips existing files.
import json, os, time
exec(open('/home/cl/scratch/video-qa/flow-driver/lib.py').read())
K = '/home/cl/scratch/video-qa/keyframes_g3/'
V = '/home/cl/scratch/video-qa/videos_g3/'
C = json.load(open(os.environ.get('CLIPS', K + 'clips_g3.json')))
only = os.environ.get('ONLY')
names = [n for n in C if not os.path.exists(V + n + '.mp4') and os.path.exists(K + 'grey/' + C[n]['frame'] + '_grey.png')]
if only: names = [n for n in names if n in only.split(',')]
# Clips listed for next month are never regenerated here: some were already generated and paid for.
skip = {l.split(' |')[0] for l in open(V + 'redo_next_month.md')} if os.path.exists(V + 'redo_next_month.md') else set()
names = [n for n in names if n not in skip]
ORDER = ['idle', 'walk', 'attack', 'cast', 'construct', 'damaged']
names.sort(key=lambda n: ORDER.index(n.rsplit('_', 1)[1]))
uploaded = set()

def groups():
    # Video tiles by their thumbnail address, newest first. Flow's titles repeat (e.g. "Building glowing ..."),
    # so only the thumbnail address identifies a video.
    return [s.split('=')[0] for s in page.locator('img[alt="Generated video thumbnail"]').evaluate_all("els=>els.map(e=>e.getAttribute('src')||'')") if s]

def pick(slot, frame):
    fn = frame + '_grey.png'
    page.get_by_role("button", name=slot, exact=True).click(); page.wait_for_timeout(1500)
    if fn not in uploaded:
        with page.expect_file_chooser() as fc:
            page.get_by_role("button", name="Upload media").click()
        fc.value.set_files(K + 'grey/' + fn); uploaded.add(fn)
    else:
        page.get_by_role("textbox", name="Search assets").fill(frame + '_grey'); page.wait_for_timeout(2000)
    import re as _re
    opt = page.get_by_role("option", name=_re.compile("^" + _re.escape(fn) + "( Image)?$")); t0 = time.time()
    while opt.count() == 0:
        if time.time() - t0 > 120: raise RuntimeError("upload of %s did not finish" % fn)
        page.wait_for_timeout(2000)
    opt.first.click(); page.wait_for_timeout(1500)
    if page.get_by_role("button", name="Add to prompt").count():
        page.get_by_role("button", name="Add to prompt").click(); page.wait_for_timeout(1500)

def video_mode():
    st = page.get_by_role("button", name="Settings trigger").inner_text().replace('\n', ' ')
    if 'Video' in st and '4s' in st and '720p' in st: return
    page.get_by_role("button", name="Settings trigger").click(); page.wait_for_timeout(1200)
    page.get_by_role("radio", name="Video").click(); page.wait_for_timeout(800)
    page.get_by_role("radio", name="Frames").click(); page.wait_for_timeout(500)
    page.get_by_role("radio", name="720p").click(); page.wait_for_timeout(500)
    page.keyboard.press("Escape"); page.wait_for_timeout(800)

grid(page)
for n in names:
    c = C[n]
    try:
        t0 = time.time()
        page.get_by_role("button", name="Videos").click(); page.wait_for_timeout(3000)
        video_mode()
        if page.get_by_role("button", name="Clear prompt").count():
            page.get_by_role("button", name="Clear prompt").click(); page.wait_for_timeout(1000)
        before = groups()
        pick("Start", c["frame"]); pick("End", c["frame"])
        tb = page.get_by_role("textbox", name="What do you want to create?")
        tb.click(); page.keyboard.insert_text(c["prompt"]); page.wait_for_timeout(500)
        st = page.get_by_role("button", name="Settings trigger").inner_text().replace('\n', ' ')
        assert '4s' in st and 'Video' in st and 'x1' in st, st
        page.get_by_role("button", name="Start generation").click()
        while True:
            page.wait_for_timeout(10000)
            now = groups()
            # A new video is a first tile whose thumbnail address was not there before.
            if now and now[0] not in before: break
            if time.time() - t0 > 900: raise RuntimeError("no new video")
        page.wait_for_timeout(5000)
        page.locator(f'img[alt="Generated video thumbnail"][src^="{now[0]}"]').first.click(); page.wait_for_timeout(2500)
        page.get_by_role("button", name="Download media").click(); page.wait_for_timeout(1000)
        with page.expect_download(timeout=180000) as d:
            page.get_by_role("menuitem", name="720p Original size").click()
        d.value.save_as(V + n + '.mp4')
        if os.path.getsize(V + n + '.mp4') == 0:
            os.remove(V + n + '.mp4'); raise RuntimeError('empty download')
        # Guard: the download must start on this clip's keyframe (a stale tile once shifted every name by one).
        import subprocess, numpy as np
        from PIL import Image
        raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', V + n + '.mp4', '-vf', 'select=eq(n\\,0),scale=160:90',
                              '-frames:v', '1', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
        f0 = np.frombuffer(raw, np.uint8).reshape(90, 160, 3).astype(float)
        kf = np.asarray(Image.open(K + 'grey/' + c['frame'] + '_grey.png').convert('RGB').resize((160, 90)), float)
        if np.abs(f0 - kf).mean() > 8:
            os.replace(V + n + '.mp4', V + n + '.suspect.mp4'); raise RuntimeError('download does not start on the keyframe')
        with open(V + 'log.md', 'a') as f:
            f.write(f"{n}.mp4 | Omni 1.2 Flash (Flow, Frames, 720p, 4s, x1, 12 credits) | grey/{c['frame']}.png start+end | {int(time.time()-t0)}s | {now[0]}\n")
        print('done', n, int(time.time() - t0), flush=True)
    except Exception as ex:
        # No retry: a failed generation may already have cost credits. Listed for next month.
        print('FAIL', n, repr(ex)[:300], flush=True)
        with open(V + 'redo_next_month.md', 'a') as f: f.write(f"{n} | failed: {repr(ex)[:150]}\n")
    page.goto(PROJECT); page.wait_for_timeout(3000)
print('ALL_DONE', flush=True)
