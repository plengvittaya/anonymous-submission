"""Dev/test split of the 29 tax_invoice photos (2026-12-07).
Groups = distinct invoices (g-41 with g-02, g-40 with g-04, g-46 with g-07) -> 26 groups.
Stratum = the group was accepted by G2 (widened R3) on the upright-corrected M4 OCR of the 2026-12-06 rerun
(any member accepted). Within each stratum the groups are shuffled with random.Random(SEED) and the first
half goes to dev, the rest to test (both strata are even, so 13/13). Usage: python make_photo_split.py <classification.csv> <photos_m4_corrected_widenedR3.json> <out.csv>"""
import csv, json, random, sys

SEED = 20261207
DUP = {'g-41': 'g-02', 'g-40': 'g-04', 'g-46': 'g-07'}

cls, res, out = sys.argv[1:4]
photos = [r['photo'] for r in csv.DictReader(open(cls, encoding='utf-8')) if r['class'] == 'tax_invoice']
acc = {'g-' + o['photo'][1:3] for o in json.load(open(res, encoding='utf-8'))['detail'] if o['accepted']}
groups = {}
for p in photos: groups.setdefault(DUP.get(p, p), []).append(p)
strata = {True: [], False: []}
for g, mem in sorted(groups.items()): strata[any(m in acc for m in mem)].append(g)
rng = random.Random(SEED); split = {}
for k in (True, False):
    gs = sorted(strata[k]); rng.shuffle(gs); h = len(gs) // 2
    for g in gs[:h]: split[g] = 'dev'
    for g in gs[h:]: split[g] = 'test'
nd = sum(v == 'dev' for v in split.values())
assert len(groups) == 26 and nd == 13, (len(groups), nd)  # both strata are even here (8 and 18 groups)
with open(out, 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['photo', 'group', 'split', 'stratum_accepted_upright'])
    for g in sorted(groups):
        for m in groups[g]: w.writerow([m, g, split[g], int(g in strata[True])])
print('seed', SEED, 'groups', len(groups), 'accepted groups', len(strata[True]),
      'dev', sum(v == 'dev' for v in split.values()), 'test', sum(v == 'test' for v in split.values()))
