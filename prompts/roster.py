import re, json, sys
S = r'"((?:[^"\\]|\\.)*)"'
def strip(t): return re.sub(r'^\s*//.*$', '', t, flags=re.M)
def entries(path, kind):
    t = strip(open(path).read())
    blocks = re.split(r'\n {8}\(\n(?= {12}(?:\w+_type_id|slug):)', t)
    out = []
    for b in blocks[1:]:
        b = "\n" + b
        g = lambda k: (m.group(1) if (m := re.search(r'\n {12}' + k + r':\s*' + S, b)) else '')
        slug = g('slug')
        if not slug: continue
        vp = re.search(r'\n {12}veo_prompts:\s*\{(.*?)\n {12}\}', b, re.S)
        prompts = dict(re.findall(r'"?(\w+)"?:\s*' + S, vp.group(1))) if vp else {}
        out.append(dict(slug=slug, kind=kind, faction=g('faction'), name=g('display_name'),
            lore=g('lore') or g('lore_description'), analogue=g('sc2_analogue'), prompts=prompts))
    return out
res = []
for root, facs in [('/home/cl/projects/space-scuffle', None), ('cat_feat_nocturne-coven-faction', {'nocturne_coven'})]:
    for f, k in [('units', 'unit'), ('structures', 'structure')]:
        for e in entries(f'{root}/assets/catalog/{f}.ron', k):
            if facs is None or e['faction'] in facs: res.append(e)
tags = {i['slug']: i['tags'] for i in json.load(open('page/prompts.json'))['identities']}
for e in res: e['tags'] = tags.get(e['slug'], [])
json.dump(res, open('roster.json', 'w'), indent=1)
from collections import Counter
print(len(res), Counter((e['faction'], e['kind'], bool(e['prompts'].get('Idle'))) for e in res))
