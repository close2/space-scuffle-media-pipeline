# Generate g3 idle keyframes with Nano Banana 3 (exec'd by run.py; page in scope). Skips files that exist.
import json, os, time
exec(open('/home/cl/scratch/video-qa/flow-driver/lib.py').read())
D = '/home/cl/scratch/video-qa/keyframes_g3/'
P = json.load(open(D + 'prompts.json'))
names = [n for n in P if not os.path.exists(D + n + '.png')]
only = os.environ.get('ONLY')
if only: names = [n for n in names if n in only.split(',')]
grid(page)
if page.get_by_role("radio", name="Image").count() == 0:
    page.get_by_role("button", name="Settings trigger").click(); page.wait_for_timeout(1000)
if page.get_by_role("radio", name="Image").get_attribute("aria-checked") != "true":
    page.get_by_role("radio", name="Image").click(); page.wait_for_timeout(800)
page.keyboard.press("Escape")
for n in names:
    for attempt in range(2):
        try:
            t0 = time.time()
            before = tiles(page)
            submit(page, P[n]['prompt'])
            src = wait_new(page, before, timeout=300)
            page.wait_for_timeout(4000)
            open_and_download(page, src, D + n + '.png')
            with open(D + 'log.md', 'a') as f:
                f.write(f"{n}.png | Nano Banana 3 (Flow, 2K, x1, thinking medium) | text | {int(time.time()-t0)}s\n")
            print('done', n, int(time.time() - t0), flush=True)
            break
        except Exception as ex:
            print('FAIL', n, attempt, repr(ex)[:200], flush=True)
            page.goto(PROJECT); page.wait_for_timeout(4000)
print('ALL_DONE', flush=True)
