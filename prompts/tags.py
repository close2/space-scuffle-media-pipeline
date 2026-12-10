import re, json, sys
root = sys.argv[1]
S = r'"((?:[^"\\]|\\.)*)"'
def strip(t): return re.sub(r'^\s*//.*$', '', t, flags=re.M)
ATTR = ['light','armored','biological','mechanical','psionic','massive']
def parts(path):
    t = strip(open(path).read())
    for p in re.split(r'\n\s*slug:\s*', t)[1:]:
        yield re.match(S, p).group(1), p
tags = {}
for slug, p in parts(f'{root}/assets/catalog/units.ron'):
    T = ['unit']
    mv = re.search(r'mover_type:\s*(\w+)', p)
    mv = mv.group(1) if mv else 'Ground'
    T.append('flying' if mv == 'Air' else 'ground')
    if mv.startswith('Cliff'): T.append('cliff-climber')
    fights = bool(re.search(r'\bweapon:\s*Some', p)) or bool(re.search(r'secondary_weapon:\s*Some', p))
    T.append('fighting' if fights else 'non-fighting')
    if fights: T.append('melee' if re.search(r'melee:\s*true', p) else 'ranged')
    if re.search(r'harvester:\s*Some', p): T.append('worker')
    e = re.search(r'max_energy:\s*([\d.]+)', p)
    if e and float(e.group(1)) > 0: T.append('caster')
    b = re.search(r'attributes:\s*\(bits:\s*(\d+)\)', p)
    if b: T += [a for i, a in enumerate(ATTR) if int(b.group(1)) >> i & 1]
    tags[slug] = T
for slug, p in parts(f'{root}/assets/catalog/structures.ron'):
    T = ['building']
    fights = bool(re.search(r'(ground|air)_weapon:\s*Some', p))
    T.append('fighting' if fights else 'non-fighting')
    if re.search(r'is_detector:\s*true', p): T.append('detector')
    e = re.search(r'max_energy:\s*([\d.]+)', p)
    if e and float(e.group(1)) > 0: T.append('caster')
    a = re.search(r'attributes:\s*\[([^\]]*)\]', p)
    if a: T += [x.strip().lower() for x in a.group(1).split(',') if x.strip().lower() in ATTR]
    tags[slug] = T
d = json.load(open('page/prompts.json'))
miss = 0
for i in d['identities']:
    i['tags'] = tags.get(i['slug']) or (miss := miss + 1) and ['unit' if i['kind']=='unit' else 'building']
json.dump(d, open('page/prompts.json','w'), indent=1)
from collections import Counter
print('missing', miss, Counter(t for i in d['identities'] for t in i['tags']))
