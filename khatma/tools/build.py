"""يبني بيانات «الختمة الموضوعية» من بيانات «رتّلها» وملفات التفاسير.

الاستعمال: python3 -I build.py <مجلد رتّلها> <مجلد التفاسير الخام> <مجلد الإخراج>
"""
import json, os, re, sys

RAT, RAW, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
AJ = os.path.join(RAT, 'Aya_Jason')

EDITIONS = {
    'mk': ('ar-tafsir-al-mukhtasar', 'المختصر في التفسير', 'مركز تفسير للدراسات القرآنية'),
    'my': ('ar-tafsir-muyassar', 'التفسير الميسر', 'مجمع الملك فهد لطباعة المصحف الشريف'),
    'sa': ('ar-tafseer-al-saddi', 'تفسير السعدي', 'عبد الرحمن بن ناصر السعدي'),
    'gh': ('al-muyassar-fi-al-gharib', 'الميسر في غريب القرآن', 'مجمع الملك فهد لطباعة المصحف الشريف'),
}

# ترتيب نزول السور (الترتيب المشهور في المصحف المصري)
NUZUL = [96,68,73,74,1,111,81,87,92,89,93,94,103,100,108,102,107,109,105,113,114,112,53,80,97,91,85,95,106,101,
         75,104,77,50,90,86,54,38,7,72,36,25,35,19,20,56,26,27,28,17,10,11,12,15,6,37,31,34,39,40,41,42,43,44,45,46,
         51,88,18,16,71,14,21,23,32,52,67,69,70,78,79,82,84,30,29,83,2,8,3,33,60,4,99,57,47,13,55,76,65,98,59,24,22,
         63,58,49,66,64,61,62,48,5,9,110]
assert len(NUZUL) == 114 and sorted(NUZUL) == list(range(1, 115)), 'ترتيب النزول غير مكتمل'
nuzul_rank = {s: i + 1 for i, s in enumerate(NUZUL)}

# جدول بداية كل صفحة (معرّف أول كلمة) من index.html في رتّلها
html = open(os.path.join(RAT, 'index.html'), encoding='utf-8').read()
m = re.search(r'const PAGE_START_IDS = \[([\d,\s]+)\]', html)
PAGE_START = [int(x) for x in m.group(1).split(',') if x.strip()]
assert len(PAGE_START) == 604, len(PAGE_START)

def page_of(wid):
    lo, hi = 0, len(PAGE_START) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if PAGE_START[mid] <= wid: lo = mid
        else: hi = mid - 1
    return lo + 1

# السور
surahs_raw = json.load(open(os.path.join(AJ, 'TB_Surah.json'), encoding='utf-8'))
surahs = []
for s in surahs_raw:
    name = re.sub(r'^سُورَةُ\s*', '', s['name'])
    surahs.append({'n': s['ID'], 'name': name, 'plain': re.sub(r'[ً-ْٰ]', '', name),
                   'ayahs': s['numberOfAyahs'], 'type': 'm' if s['revelationType'] == 'Meccan' else 'd',
                   'nuzul': nuzul_rank[s['ID']]})
counts = {s['n']: s['ayahs'] for s in surahs}
assert sum(counts.values()) == 6236

# النص الإملائي المشكول
text = {}
for r in json.load(open(os.path.join(AJ, 'TB_Quran.json'), encoding='utf-8')):
    if r['TranslationID'] == 1:
        text[(r['SuraID'], r['AyahID'])] = r['AyahText'].strip()
assert len(text) == 6236, len(text)

# كلمات المصحف (رموز خط الصفحات) وصفحة كل كلمة
v4 = json.load(open(os.path.join(AJ, 'v4_word_by_word.json'), encoding='utf-8'))
glyphs = {}
for w in sorted(v4.values(), key=lambda w: w['id']):
    key = (int(w['surah']), int(w['ayah']))
    p = page_of(w['id'])
    segs = glyphs.setdefault(key, [])
    if segs and segs[-1][0] == p: segs[-1][1] += ' ' + w['text']
    else: segs.append([p, w['text']])
assert len(glyphs) == 6236, len(glyphs)

# التفاسير
taf = {k: {} for k in EDITIONS}
intros = {}
for k, (slug, _, _) in EDITIONS.items():
    for n in range(1, 115):
        for a in json.load(open(os.path.join(RAW, slug, f'{n}.json'), encoding='utf-8')):
            t = (a.get('text') or '').strip()
            if k == 'my' and '[التفسير]' in t:
                intro, t = t.split('[التفسير]', 1)
                intros[int(a['surah'])] = intro.strip()
                t = t.strip()
            if t: taf[k][(int(a['surah']), int(a['ayah']))] = t

os.makedirs(os.path.join(OUT, 's'), exist_ok=True)
stats = {k: 0 for k in EDITIONS}
for s in surahs:
    n = s['n']
    ayahs = []
    for a in range(1, s['ayahs'] + 1):
        item = {'t': text[(n, a)], 'g': glyphs[(n, a)]}
        for k in EDITIONS:
            v = taf[k].get((n, a))
            if v is None and k == 'sa':
                # السعدي يفسّر أحياناً آيات معاً: نشير إلى أول آية فيها التفسير
                b = a - 1
                while b >= 1 and (n, b) not in taf['sa']: b -= 1
                if b >= 1: item['saRef'] = b
            elif v is not None:
                item[k] = v; stats[k] += 1
        ayahs.append(item)
    out = {'n': n, 'intro': intros.get(n, ''), 'a': ayahs}
    with open(os.path.join(OUT, 's', f'{n}.json'), 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

# نص مبسّط للبحث (بلا تشكيل) في ملف واحد
def plain(t):
    t = re.sub(r'[ؐ-ًؚ-ٰٟۖ-ۭ]', '', t)
    t = re.sub('[إأآٱ]', 'ا', t).replace('ى', 'ي').replace('ة', 'ه').replace('ؤ', 'و').replace('ئ', 'ي')
    return t
search = [[n, a, plain(text[(n, a)])] for (n, a) in sorted(text)]
with open(os.path.join(OUT, 'search.json'), 'w', encoding='utf-8') as f:
    json.dump(search, f, ensure_ascii=False, separators=(',', ':'))

meta = {'surahs': surahs, 'editions': [{'key': k, 'slug': v[0], 'name': v[1], 'author': v[2]} for k, v in EDITIONS.items()]}
with open(os.path.join(OUT, 'meta.json'), 'w', encoding='utf-8') as f:
    json.dump(meta, f, ensure_ascii=False, separators=(',', ':'))

print('تم. عدد الآيات لكل تفسير:', stats, '— مقدمات السور:', len(intros))
