"""RQ3 (revised): automatic-acceptance gates evaluated WITHOUT ground-truth leakage.
Sum-check now compares extracted items with the OCR-extracted total/base (not the reference total).
Fully correct = header (date, base, VAT, total) + all line items (amount, qty, price) + all product codes.
Gates: G0 header rules only; G1 item sum-check only; G2 header rules AND sum-check (proposed);
       C(t) mean PaddleOCR confidence >= t (baseline, PaddleOCR engines only).
Output gates.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eval2 as E, items as I, rules
from eval_items import ref_items
from scipy.stats import beta

LEVELS = {"Q1": (HERE, "/tmp/p200"), "Q2": (f"{HERE}/q/Q2", "/tmp/q/Q2"), "Q3": (f"{HERE}/q/Q3", "/tmp/q/Q3"), "Q4": (f"{HERE}/q/Q4", "/tmp/q/Q4")}

def cp_low(k, n, a=0.05):
    return 0.0 if k == 0 else float(beta.ppf(a / 2, k, n - k + 1))

CMIN = {}
def bill_text(eng, b):
    ps = [p for p in b["pages"] if not (len(b["pages"]) > 1 and "ซ้ำ" in b["note"] and p != b["pages"][0])]
    parts = [E.load(eng, p) for p in ps]
    confs = [l["conf"] for _, _, ls in parts if ls for l in ls]
    CMIN[id(b)] = min(confs) if confs else None
    return "\n".join(t for t, _, _ in parts), (sum(confs) / len(confs) if confs else None)

def items_eval(txt, b, f):
    its, _ = I.extract(txt)
    tot, base = f.get("total"), f.get("base")
    tgts = [x for x in (tot, base) if x is not None]
    sum_ok = False
    if its and tgts:
        for t in tgts:
            its2, ok = I.reconcile(its, t, t)
            if ok: its, sum_ok = its2, True; break
    ref = ref_items(b); used = set(); m = []
    for r in ref:
        k = next((j for j, x in enumerate(its) if j not in used and abs(x["amount"] - r["amount"]) < 0.015), None)
        if k is not None: used.add(k); m.append((r, its[k]))
    strict = len(m) == len(ref) == len(its) and all(abs(r["qty"] - x["qty"]) < 0.001 and abs(r["price"] - x["price"]) < 0.015 for r, x in m)
    amt = len(m) == len(ref) == len(its)
    return sum_ok, strict, amt, sorted(round(x["amount"], 2) for x in its)

res = {}
for lv, (root, img) in LEVELS.items():
    E.ROOT, E.IMG_DIR = root, img
    rows = E.run(("M1", "M3", "M4", "M6", "M7"))
    per = {}
    for k, eng in (("M1", "tess"), ("M4", "paddle"), ("M6", "typhoon"), ("M7", "typhoon2"), ("H", None), ("H7", None)):
        L = []
        for i, b in enumerate(E.B):
            r = rows[i]
            e = {"H": "typhoon", "H7": "typhoon2"}.get(k, eng)
            txt, conf = bill_text(e, b)
            f = rules.extract(txt)
            hdr_ok = not rules.checks(f)
            sum_ok, items_ok, amt_ok, amts = items_eval(txt, b, f)
            fails = rules.checks(f); cmin = CMIN.get(id(b))
            if k in ("H", "H7"):   # hybrid: header + items from Typhoon, codes from M4
                src = r["M6" if k == "H" else "M7"]
                doc, codes_ok = src["doc"], r["M4"]["codes_ok"]
                _, conf = bill_text("paddle", b)
            else:
                doc, codes_ok, src = r[k]["doc"], r[k]["codes_ok"], r[k]
            L.append(dict(bill=i + 1, doc=doc, items_ok=items_ok, codes_ok=codes_ok, full=bool(doc and items_ok and codes_ok),
                          data_ok=bool(doc and items_ok), amt_ok=amt_ok, money=bool(src['base'] and src['vat'] and src['total']), date=bool(src['date']), taxid=src['taxid'], hdr=hdr_ok, sum=sum_ok, conf=conf, cmin=cmin, fails=fails, ext={kk: f.get(kk) for kk in ('date','taxid','base','vat','total')}, amts=amts, n_ref=len(ref_items(b)), kind=('POS' if 'POS' in b['note'] else 'จาง' if 'จาง' in b['note'] else 'ปกติ')))
        per[k] = L
    res[lv] = per
    for k, L in per.items():
        g = {"G0": [x for x in L if x["hdr"]], "G1": [x for x in L if x["sum"]], "G2": [x for x in L if x["hdr"] and x["sum"]]}
        print(lv, k, "full", sum(x["full"] for x in L), {n: (sum(x["full"] for x in v), sum(x["data_ok"] for x in v), len(v)) for n, v in g.items()}, flush=True)
json.dump(res, open(f"{HERE}/gates.json", "w"), ensure_ascii=False)
