# Clips through Gemini Omni 1.2 Flash on Vertex AI's Interactions API (OAuth via gcloud), for the weeks Flow has no
# credits. It sends exactly the request the game repository's asset_baker builds (crates/asset_baker/src/omni_client.rs):
#   POST https://aiplatform.googleapis.com/v1beta1/projects/<project>/locations/global/interactions
#   {"model", "input": [text, start image, end image], "response_format": {"type": "video", "aspect_ratio": "16:9",
#    "resolution": "720p", "duration": "4s"}, "background": true, "store": true,
#    "generation_config": {"video_config": {"task": "image_to_video"}}}
# The text is the clip prompt (the same text Flow gets) plus the omni_client.rs sentence stating the two pictures'
# roles; no negative prompt (g3 sends none, media_style.ron). Pictures are the grey-flattened keyframes, inline base64.
# Then it polls GET .../interactions/<id> until the status is terminal and saves the video (inline data, or an HTTPS
# URI fetched with the token and redirects followed without it).
#
# Usage: python3 omni_api.py   with env
#   JOBS   JSON file {stem: {"start": png, "end": png, "prompt": str}} (as clips_v2.py)
#   OUTDIR where <stem>.mp4 goes; stems whose mp4 exists are skipped
#   LOG    log.md to append one line per accepted download to
#   SPEND  api_spend.md (one line per started request, running total; appended)
#   CAP_CENTS  the spend cap; a start that would pass it is not sent (stops the run)
#   ONLY   optional comma list of stems
#   GCLOUD gcloud binary; ENV_FILE the .env holding GOOGLE_CLOUD_PROJECT (never printed or written)
# Every started request costs 45 cents (assets/media/veo_budget.ron). A POST refused before an interaction exists
# (HTTP 4xx, no id) is written with 0 cents and its status. Each download is checked with ffprobe (H.264, 1280x720,
# 24 fps, 96 +-6 frames, an audio track); another size or rate stops the run (exit 3), never resampled.
import base64, datetime, fcntl, hashlib, json, os, subprocess, sys, time
import numpy as np
import requests
from PIL import Image

MODEL = 'gemini-omni-1.2-flash'
HOST = 'https://aiplatform.googleapis.com/v1beta1'
PRICE = 45
ROLES = ("\n\nThe first image is the first frame of the video and the second image is its last frame: the video "
         "starts exactly on the first image and ends exactly on the second.")
GEN = 'Omni 1.2 Flash (Vertex API, Interactions, 720p, 4s, $0.45)'

J = json.load(open(os.environ['JOBS'])); OUT = os.environ['OUTDIR']; LOG = os.environ['LOG']
SPEND = os.environ['SPEND']; CAP = int(os.environ['CAP_CENTS'])
GCLOUD = os.environ.get('GCLOUD', '/home/cl/scratch/google-cloud-sdk/bin/gcloud')
ENV_FILE = os.environ.get('ENV_FILE', '/home/cl/projects/space-scuffle/.env')
only = os.environ.get('ONLY')
names = [n for n in J if not os.path.exists(os.path.join(OUT, n + '.mp4'))]
if only: names = [n for n in names if n in only.split(',')]


def project():
    for line in open(ENV_FILE):
        k, _, v = line.strip().partition('=')
        if k == 'GOOGLE_CLOUD_PROJECT' and v.strip():
            return v.strip().strip('"\'')
    sys.exit('GOOGLE_CLOUD_PROJECT missing in ' + ENV_FILE)


PROJECT = project()


def red(text):
    """Never let the project id reach a log, the terminal or a commit."""
    return str(text).replace(PROJECT, '<project>')


def headers():
    tok = subprocess.run([GCLOUD, 'auth', 'print-access-token'], capture_output=True, text=True)
    if tok.returncode != 0 or not tok.stdout.strip():
        raise SystemExit('gcloud auth print-access-token failed: ' + red(tok.stderr)[-300:])
    return {'Authorization': 'Bearer ' + tok.stdout.strip(), 'x-goog-user-project': PROJECT,
            'Content-Type': 'application/json'}


def spent():
    total = 0
    if os.path.exists(SPEND):
        for line in open(SPEND):
            if line.startswith('| 20'):
                total += int(line.split('|')[6].strip())
    return total


def spend_line(stem, iid, outcome, cents):
    # Several runs may append at once (a regeneration beside the main run): the lock keeps the running total exact.
    with open('/home/cl/scratch/mp-run/api/spend.lock', 'w') as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        _spend_line(stem, iid, outcome, cents)


def _spend_line(stem, iid, outcome, cents):
    total = spent() + cents
    if not os.path.exists(SPEND):
        with open(SPEND, 'w') as f:
            f.write('# API spend of the g3 mode clips (Vertex AI, Interactions API)\n\n'
                    'One line per started request, written when the request was sent (outcome updated in a later line '
                    'if needed). Price: 45 cents per started generation (game repository, assets/media/veo_budget.ron). '
                    'Cap for this task: $60.00.\n\n'
                    '| time (UTC) | stem | model | interaction id | outcome | cents | running total (cents) |\n'
                    '|---|---|---|---|---|---|---|\n')
    with open(SPEND, 'a') as f:
        now = datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
        f.write(f'| {now} | {stem} | {MODEL} | {iid} | {red(outcome)} | {cents} | {total} |\n')


def img(path):
    data = open(path, 'rb').read()
    assert data[:8] == b'\x89PNG\r\n\x1a\n', path
    return {'type': 'image', 'data': base64.b64encode(data).decode(), 'mime_type': 'image/png'}


def find_video(v):
    if isinstance(v, dict):
        if v.get('type') == 'video' or str(v.get('mime_type') or v.get('mimeType') or '').startswith('video/'):
            for k in ('data', 'uri', 'gcs_uri'):
                if isinstance(v.get(k), str) and v[k]:
                    return k, v[k]
        for c in v.values():
            r = find_video(c)
            if r: return r
    elif isinstance(v, list):
        for c in v:
            r = find_video(c)
            if r: return r
    return None


def save(found, dst):
    kind, val = found
    if kind == 'data':
        open(dst, 'wb').write(base64.b64decode(val)); return
    if kind != 'uri' or not val.startswith('https://'):
        raise RuntimeError('video only at a non-HTTPS URI: ' + red(val.split('?')[0]))
    url, auth = val, True
    for _ in range(5):
        r = requests.get(url, headers=headers() if auth else {}, allow_redirects=False, timeout=300)
        if 200 <= r.status_code < 300:
            open(dst, 'wb').write(r.content); return
        if not (300 <= r.status_code < 400) or not r.headers.get('location', '').startswith('https://'):
            raise RuntimeError('download HTTP %d' % r.status_code)
        url, auth = r.headers['location'], False
    raise RuntimeError('too many redirects')


def probe(dst):
    p = json.loads(subprocess.run(['ffprobe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', dst],
                                  capture_output=True, text=True).stdout)
    v = [s for s in p['streams'] if s['codec_type'] == 'video'][0]
    a = [s for s in p['streams'] if s['codec_type'] == 'audio']
    num, den = map(int, v['r_frame_rate'].split('/'))
    return {'codec': v['codec_name'], 'w': v['width'], 'h': v['height'], 'fps': num / den,
            'frames': int(v.get('nb_read_frames', 0)), 'audio': len(a)}


def first_frame_diff(mp4, png):
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', mp4, '-vf', 'select=eq(n\\,0),scale=160:90', '-frames:v', '1',
                          '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-'], capture_output=True).stdout
    f0 = np.frombuffer(raw, np.uint8).reshape(90, 160, 3).astype(float)
    kf = np.asarray(Image.open(png).convert('RGB').resize((160, 90)), float)
    return float(np.abs(f0 - kf).mean())


def kn(q):
    return 'grey/' + os.path.basename(q)[:-4].removesuffix('_grey') + '.png'


def start(n, c, t0):
    """Sends the paid request; returns (interaction id, first response) or (None, None)."""
    if spent() + PRICE > CAP:
        print('CAP', n, spent(), flush=True); sys.exit(2)
    body = {'model': MODEL, 'input': [{'type': 'text', 'text': c['prompt'].rstrip() + ROLES}, img(c['start']), img(c['end'])],
            'response_format': {'type': 'video', 'aspect_ratio': '16:9', 'resolution': '720p', 'duration': '4s'},
            'background': True, 'store': True, 'generation_config': {'video_config': {'task': 'image_to_video'}}}
    try:
        r = requests.post(url_create, headers=headers(), data=json.dumps(body), timeout=120)
    except requests.RequestException as ex:
        spend_line(n, '-', 'POST failed in transit (counted): ' + type(ex).__name__, PRICE)
        print('FAIL', n, 'transit', type(ex).__name__, flush=True); return None, None
    if r.status_code >= 400:
        cents = 0 if 400 <= r.status_code < 500 else PRICE
        spend_line(n, '-', 'refused HTTP %d %s' % (r.status_code, red(r.text)[:160].replace('|', '/').replace('\n', ' ')), cents)
        print('FAIL', n, 'HTTP', r.status_code, red(r.text)[:400], flush=True)
        if r.status_code in (401, 403, 429): sys.exit(4)
        return None, None
    js = r.json(); iid = str(js.get('id') or js.get('name') or '').split('/')[-1]
    spend_line(n, iid or '-', 'started', PRICE)
    if not iid:
        print('FAIL', n, 'no interaction id', red(json.dumps(js))[:300], flush=True); return None, None
    return iid, js


def finish(n, c, t0, iid, js):
    """Polls interaction iid until it ends, then downloads and checks the clip."""
    status, err = js.get('status', ''), None
    while status not in ('completed', 'failed', 'cancelled', 'incomplete'):
        if time.time() - t0 > 1800: err = 'poll timeout 1800 s'; break
        time.sleep(10)
        try:
            g = requests.get(f'{url_create}/{iid}', headers=headers(), timeout=120)
        except requests.RequestException:
            continue
        if g.status_code >= 400: print('poll HTTP', g.status_code, flush=True); continue
        js = g.json(); status = js.get('status', '')
    dst = os.path.join(OUT, n + '.mp4')
    try:
        if err: raise RuntimeError(err)
        if status != 'completed': raise RuntimeError('status %s %s' % (status, red(json.dumps(js.get('error', '')))[:200]))
        found = find_video(js)
        if not found: raise RuntimeError('completed without video')
        save(found, dst)
        p = probe(dst)
        if (p['w'], p['h']) != (1280, 720) or abs(p['fps'] - 24) > 0.01:
            os.replace(dst, dst[:-4] + '.badformat.mp4')
            spend_line(n, iid, 'downloaded, wrong format %s (run stopped)' % p, 0)
            print('FORMAT', n, p, flush=True); sys.exit(3)
        if p['codec'] != 'h264' or not (90 <= p['frames'] <= 102) or p['audio'] < 1:
            os.replace(dst, dst[:-4] + '.badformat.mp4')
            raise RuntimeError('format %s' % p)
        diff = first_frame_diff(dst, c['start'])
        if diff > 8:
            os.replace(dst, dst[:-4] + '.suspect.mp4'); raise RuntimeError('does not start on the start picture (%.1f)' % diff)
        spend_line(n, iid, 'completed, downloaded (%d frames)' % p['frames'], 0)
        se = kn(c['start']) + ' start+end' if c['start'] == c['end'] else kn(c['start']) + ' start, ' + kn(c['end']) + ' end'
        with open(LOG, 'a') as f:
            f.write(f"{n}.mp4 | {GEN} | {se} | {int(time.time() - t0)}s | interaction {iid}\n")
        print('done', n, int(time.time() - t0), p['frames'], flush=True)
    except Exception as ex:
        spend_line(n, iid, 'failed: ' + red(str(ex))[:160].replace('|', '/'), 0)
        print('FAIL', n, red(repr(ex))[:300], flush=True)


url_create = f'{HOST}/projects/{PROJECT}/locations/global/interactions'
CLAIMS = os.path.join(OUT, '_claims'); os.makedirs(CLAIMS, exist_ok=True)
STOP = os.environ.get('STOP_FILE', os.path.join(OUT, '_STOP'))
RESUME = dict(x.split('=', 1) for x in os.environ.get('RESUME', '').split(',') if x)


def claim(n):
    """Several workers may share a job file: a stem is generated by the worker that creates its claim first."""
    try:
        os.close(os.open(os.path.join(CLAIMS, n), os.O_CREAT | os.O_EXCL | os.O_WRONLY)); return True
    except FileExistsError:
        return False


for n in names:
    c = J[n]; t0 = time.time()
    if os.path.exists(STOP):
        print('STOPPED before', n, flush=True); break
    if os.path.exists(os.path.join(OUT, n + '.mp4')) or not claim(n):
        continue
    if n in RESUME:
        iid, js = RESUME[n], {}
        print('resume', n, iid, flush=True)
    else:
        iid, js = start(n, c, t0)
        if not iid: continue
    finish(n, c, t0, iid, js)
print('ALL_DONE', spent(), flush=True)
