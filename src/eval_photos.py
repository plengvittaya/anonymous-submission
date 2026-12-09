"""Rerun (2026-12-06): photo evaluation, same logic as รอบรวม_M0-M5/eval_photos_m7.py, for any OCR folder
(PaddleOCR line JSON -> rowtext, as in test_eval.page_text). Usage: python eval_photos.py <ocr_dir> <out.json> [widen]
accepted = G2 (R1-R3, R5 and R6 header rules and R4 sum-check); amounts checked against the Aug/Sep/Oct reports (base & VAT)
and the October ground truth B (total & VAT)."""
import json, glob, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data, rules, items as I, openpyxl
from eval2 import rowtext
if len(sys.argv) > 3 and sys.argv[3] == "widen": rules.DATE_MONTHS = (1, 12)
B = data.B
eq = lambda a, b: a is not None and b is not None and abs(a - b) < 0.015
rep = []
for mname in ["สิงหาคม", "กันยายน", "ตุลาคม"]:
    ws = openpyxl.load_workbook(f"data/reports/รายงานภาษีซื้อแยกไซต์งาน {mname} 2569.xlsx", data_only=True).active
    for r in range(1, ws.max_row + 1):
        b_, v = ws.cell(r, 6).value, ws.cell(r, 7).value
        if isinstance(b_, (int, float)) and isinstance(v, (int, float)): rep.append((mname, round(b_, 2), round(v, 2)))
out = []
for fn in sorted(glob.glob(os.path.join(sys.argv[1], 'p*.json'))):
    d = json.load(open(fn)); t = d.get('text') if 'text' in d else rowtext(d.get('lines') or [])
    t = t or ''
    f = rules.extract(t); hdr = not rules.checks(f)
    its, _ = I.extract(t); sm = False
    for x in [f.get('total'), f.get('base')]:
        if x is not None and its and I.reconcile(its, x, x)[1]: sm = True; break
    m = [i + 1 for i, b in enumerate(B) if eq(f.get('total'), b['total']) and eq(f.get('vat'), b['vat'])]
    r = [x for x in rep if eq(f.get('base'), x[1]) and eq(f.get('vat'), x[2])]
    out.append(dict(photo=os.path.basename(fn), accepted=hdr and sm, hdr=hdr, sum=sm, total=f.get('total'), vat=f.get('vat'),
                    base=f.get('base'), date=f.get('date'), dev_bill=m, report_match=[x[0] for x in r[:1]],
                    amounts_match=bool(m or r), fails=rules.checks(f)))
for o in out: print({k: v for k, v in o.items() if k != 'fails'}, o['fails'])
A = [o for o in out if o['accepted']]
summary = dict(photos=len(out), accepted=len(A), accepted_amounts_match=sum(o['amounts_match'] for o in A),
               accepted_no_match=[o['photo'] for o in A if not o['amounts_match']], amounts_match_any=sum(o['amounts_match'] for o in out),
               amounts_match_photos=[o['photo'] for o in out if o['amounts_match']], accepted_photos=[o['photo'] for o in A])
print(summary)
json.dump(dict(summary=summary, detail=out), open(sys.argv[2], 'w'), ensure_ascii=False, indent=1)
