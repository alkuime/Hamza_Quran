"""يتحقق من مراجع الآيات في topics_src.json ويطبع نص كل آية للمراجعة، ثم يكتب topics.json."""
import json, sys
src, data_dir = sys.argv[1], sys.argv[2]
t = json.load(open(src, encoding='utf-8'))
meta = json.load(open(f'{data_dir}/meta.json', encoding='utf-8'))
counts = {s['n']: s['ayahs'] for s in meta['surahs']}
cache = {}
def ayah(s, a):
    if s not in cache: cache[s] = json.load(open(f'{data_dir}/s/{s}.json', encoding='utf-8'))
    return cache[s]['a'][a - 1]['t']
bad = 0
for tid, tp in t['topics'].items():
    seen = set()
    print(f"\n## {tp['name']} ({len(tp['refs'])})")
    for r in tp['refs']:
        s, a = map(int, r.split(':'))
        if s not in counts or not (1 <= a <= counts[s]): print('  !! خارج الحدود', r); bad += 1; continue
        if r in seen: print('  !! مكرر', r); bad += 1
        seen.add(r)
        print(f'  {r:7} {ayah(s, a)[:90]}')
for d in t['domains']:
    for x in d['topics']: assert x in t['topics'], x
for tr in t['tracks']:
    for x in tr['topics']: assert x in t['topics'], x
assert bad == 0, bad
json.dump(t, open(f'{data_dir}/topics.json', 'w', encoding='utf-8'), ensure_ascii=False, separators=(',', ':'))
print('\nOK topics:', len(t['topics']), 'tracks:', len(t['tracks']))
