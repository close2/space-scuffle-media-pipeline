# Re-download the newest Flow video tiles (no generation) to match a clip by its first frame.
import os, time
exec(open('/home/cl/scratch/video-qa/flow-driver/lib.py').read())
O = '/home/cl/scratch/media-coven/recover/'
N = int(os.environ.get('N', '3'))
grid(page); page.wait_for_timeout(3000)
def groups():
    return [s.split('=')[0] for s in page.locator('img[alt="Generated video thumbnail"]').evaluate_all("els=>els.map(e=>e.getAttribute('src')||'')") if s]
g = groups()[:N]
for i, src in enumerate(g):
    page.locator(f'img[alt="Generated video thumbnail"][src^="{src}"]').first.click(); page.wait_for_timeout(2500)
    page.get_by_role("button", name="Download media").click(); page.wait_for_timeout(1000)
    with page.expect_download(timeout=180000) as d:
        page.get_by_role("menuitem", name="720p Original size").click()
    d.value.save_as(O + f'tile{i}.mp4'); print('saved', i, src[-30:], flush=True)
    with open(O + f'tile{i}.url', 'w') as f: f.write(src)
    page.goto(PROJECT); page.wait_for_timeout(3000)
