# Flatten g3 keyframes onto exact #808080 (Flow video frames), 1280x720 is left to Flow; keep 2K.
import os, sys
from PIL import Image
D = '/home/cl/scratch/video-qa/keyframes_g3/'
for f in sorted(os.listdir(D)):
    if not f.endswith('.png'): continue
    out = D + 'grey/' + f[:-4] + '_grey.png'
    if os.path.exists(out): continue
    im = Image.open(D + f).convert('RGBA')
    bg = Image.new('RGBA', im.size, (128, 128, 128, 255)); bg.alpha_composite(im)
    bg.convert('RGB').save(out)
print('flattened')
