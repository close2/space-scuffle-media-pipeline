# State keyframes: upload the idle keyframe as an ingredient, then generate with Nano Banana 3. Skips existing files.
import json, os, time
exec(open('/home/cl/scratch/video-qa/flow-driver/lib.py').read())
D = '/home/cl/scratch/video-qa/keyframes_g3/'
P = json.load(open(D + 'kf_states_g3.json'))
names = [n for n in P if not os.path.exists(D + n + '.png')]
only = os.environ.get('ONLY')
if only: names = [n for n in names if n in only.split(',')]
uploaded = set()
REFDIR = '/home/cl/scratch/media-coven/refs/'
REFNAME = {'tunnel_maw_dome_idle': 'tunnel_maw_dome_idle_r2'}

def add_ref(ref):
    ref = REFNAME.get(ref, ref); fn = ref + '.png'
    page.get_by_role("button", name="Add ingredients to the prompt box").click(); page.wait_for_timeout(2000)
    if fn not in uploaded:
        with page.expect_file_chooser() as fc:
            page.get_by_role("button", name="Upload media").click()
        fc.value.set_files((REFDIR if ref.endswith('_r2') else D) + fn)
        uploaded.add(fn)
    else:
        page.get_by_role("textbox", name="Search assets").fill(ref); page.wait_for_timeout(2000)
    opt = page.get_by_role("option", name=fn + " Image", exact=True)
    t0 = time.time()
    while opt.count() == 0:
        if time.time() - t0 > 120: raise RuntimeError("upload of %s did not finish" % fn)
        page.wait_for_timeout(2000)
    opt.first.click(); page.wait_for_timeout(1500)
    if page.get_by_role("button", name="Add to prompt").count() and page.get_by_role("button", name="Ingredient", exact=True).count() == 0:
        page.get_by_role("button", name="Add to prompt").click(); page.wait_for_timeout(1500)
    nI = page.get_by_role("button", name="Ingredient", exact=True).count()
    assert nI == 1, "ingredient count %d" % nI

grid(page)
for n in names:
    for attempt in range(2):
        try:
            t0 = time.time()
            if page.get_by_role("button", name="Clear prompt").count():
                page.get_by_role("button", name="Clear prompt").click(); page.wait_for_timeout(800)
            add_ref(P[n]['ref'])
            page.wait_for_timeout(3000)
            before = tiles(page)
            submit(page, P[n]['prompt'])
            src = wait_new(page, before, timeout=300)
            page.wait_for_timeout(4000)
            open_and_download(page, src, D + n + '.png')
            with open(D + 'log.md', 'a') as f:
                f.write(f"{n}.png | Nano Banana 3 (Flow, 2K, x1, thinking medium) | text + {P[n]['ref']}.png ingredient | {int(time.time()-t0)}s\n")
            print('done', n, int(time.time() - t0), flush=True)
            break
        except Exception as ex:
            print('FAIL', n, attempt, repr(ex)[:300], flush=True)
            page.goto(PROJECT); page.wait_for_timeout(4000)
print('ALL_DONE', flush=True)
