"""Exploratory follow-up to Section 4.5 (10 Dec 2026): gate G2 (R1-R6, R4 sum-check) on the 29 tax-invoice
photographs for several recognizer/image conditions, e.g. M4, M6 and M7 on the raw and the corrected
(upright.py: rotated, deskewed, cropped) photographs.

Usage (run from src/, data under src/data/ or DATA_DIR, BUYER_TAX_ID set in the environment):
    python eval_photo_vlm.py <out_prefix> "M7 corrected=<ocr_dir>" "M6 raw=<ocr_dir>" ...
Each <ocr_dir> holds pXX.json files (XX = photo number of g-XX), as written by run_paddle.py or run_typhoon2.py.

Gate: rules.py with the widened R3 window (DATE_MONTHS = (1, 12), B.E. 2568-2570), R5 and R6 on, and the
R4 item-sum check of items.reconcile (one surplus row may be dropped).
Monetary correctness: total+VAT equal to an October ground-truth invoice (data.B), or base+VAT equal to a row of
the August, September or October purchase-tax report (data/reports). Photos that are in no report can be given
reference values in a JSON file outside the repository, {"g-21": [total, vat], ...}, named by PHOTO_REF; g-09 is
compared with the "M4 raw" reading when that condition is run and accepts it.
Writes <out_prefix>.json (counts and photo ids) and <out_prefix>_decisions.csv (one row per photo and condition:
accepted, failed rules, monetarily correct). Neither output contains amounts, dates, tax IDs or supplier names,
and the buyer tax ID is never printed."""
import sys, os, json, glob, csv
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import rules, items as I                       # imported before DATA_DIR is put on the path
sys.path.insert(1, os.environ.get("DATA_DIR", "."))
import importlib, openpyxl
data = importlib.import_module(os.environ.get("BILL_DATA", "data"))

rules.DATE_MONTHS = (1, 12)
REPO = os.path.dirname(HERE)
GROUP = {"g-41": "g-02", "g-40": "g-04", "g-46": "g-07"}   # the same invoice photographed twice
EXPOSED = {"g-02", "g-04", "g-11"}   # invoice groups seen before the 7 Dec 2026 split (23 invoices remain)
FAIL_CODE = {"เลขผู้เสียภาษีไม่ผ่าน checksum": "R1", "ไม่พบยอดรวม/VAT": "R2", "มูลค่า+VAT≠ยอดรวม": "R2",
             "ไม่พบวันที่": "R3", "ไม่พบเลขผู้ซื้อ (R5)": "R5", "ระบุว่าไม่ใช่ใบกำกับภาษี (R6)": "R6"}
eq = lambda a, b: a is not None and b is not None and abs(a - b) < 0.015


def rowtext(lines, step=18):
    ls = sorted(lines, key=lambda l: (round(((l["box"][0][1] + l["box"][2][1]) / 2) / step), l["box"][0][0]))
    rows, cur, key = [], [], None
    for l in ls:
        k = round(((l["box"][0][1] + l["box"][2][1]) / 2) / step)
        if key is not None and k != key: rows.append(" ".join(cur)); cur = []
        cur.append(l["text"]); key = k
    rows.append(" ".join(cur)); return "\n".join(rows)


def page_text(path):
    d = json.load(open(path, encoding="utf-8"))
    return (d["text"] if "text" in d else rowtext(d.get("lines") or [])) or ""


def gate(t):
    f = rules.extract(t); fails = rules.checks(f); its, _ = I.extract(t); s_ok = False
    for tg in [x for x in (f.get("total"), f.get("base")) if x is not None]:
        if its and I.reconcile(its, tg, tg)[1]: s_ok = True; break
    codes = sorted({FAIL_CODE.get(x, x) for x in fails} | (set() if s_ok else {"R4"}))
    return not fails and s_ok, f, codes


def main():
    prefix, conds = sys.argv[1], dict(a.split("=", 1) for a in sys.argv[2:])
    cls = {r["photo"]: r["class"] for r in csv.DictReader(open(f"{REPO}/data/photo_classification.csv", encoding="utf-8"))}
    rep_dir = os.path.join(os.environ.get("DATA_DIR", "."), "data", "reports")
    if not os.path.isdir(rep_dir): rep_dir = "data/reports"
    rep = []
    for mname in ["สิงหาคม", "กันยายน", "ตุลาคม"]:
        ws = openpyxl.load_workbook(f"{rep_dir}/รายงานภาษีซื้อแยกไซต์งาน {mname} 2569.xlsx", data_only=True).active
        for r in range(1, ws.max_row + 1):
            b_, v = ws.cell(r, 6).value, ws.cell(r, 7).value
            if isinstance(b_, (int, float)) and isinstance(v, (int, float)): rep.append((round(b_, 2), round(v, 2)))
    ref = {k: tuple(v) for k, v in json.load(open(os.environ["PHOTO_REF"], encoding="utf-8")).items()} \
        if os.environ.get("PHOTO_REF") else {}

    R = {}
    for name, d in conds.items():
        res = {}
        for fn in sorted(glob.glob(os.path.join(d, "p*.json"))):
            g = "g-" + os.path.basename(fn)[1:3]
            if cls.get(g) != "tax_invoice": continue
            a, f, codes = gate(page_text(fn))
            m = any(eq(f.get("total"), b["total"]) and eq(f.get("vat"), b["vat"]) for b in data.B) or \
                any(eq(f.get("base"), x[0]) and eq(f.get("vat"), x[1]) for x in rep)
            res[g] = dict(accepted=a, fails=codes, total=f.get("total"), vat=f.get("vat"), correct=m)
        R[name] = res
    g9 = R.get("M4 raw", {}).get("g-09")
    if g9 and g9["accepted"]: ref.setdefault("g-09", (g9["total"], g9["vat"]))
    for res in R.values():
        for g, o in res.items():
            if not o["correct"] and g in ref: o["correct"] = eq(o["total"], ref[g][0]) and eq(o["vat"], ref[g][1])

    inv = lambda gs: sorted({GROUP.get(g, g) for g in gs})
    out = {"conditions": {}, "unions": {}}
    with open(f"{prefix}_decisions.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["photo", "invoice", "exposed", "condition", "accepted", "failed_rules", "monetarily_correct"])
        for name, res in R.items():
            for g, o in res.items():
                w.writerow([g, GROUP.get(g, g), "yes" if GROUP.get(g, g) in EXPOSED else "no", name,
                            "yes" if o["accepted"] else "no", ";".join(o["fails"]), "yes" if o["correct"] else "no"])
            acc = [g for g, o in res.items() if o["accepted"]]; wrong = [g for g in acc if not res[g]["correct"]]
            di = inv(acc); fr = {}
            for g, o in res.items():
                if not o["accepted"]:
                    for c in o["fails"]: fr[c] = fr.get(c, 0) + 1
            out["conditions"][name] = dict(photos=len(res), accepted=len(acc), wrong=len(wrong), accepted_ids=acc,
                                           wrong_ids=wrong, invoices=len(di), invoices_excl_exposed=len([g for g in di if g not in EXPOSED]),
                                           reject_reasons=dict(sorted(fr.items())))
            print(f"{name:14s} photos {len(res)} accepted {len(acc)} wrong {len(wrong)} invoices {len(di)}/26 "
                  f"(excl. exposed {out['conditions'][name]['invoices_excl_exposed']}/23) {acc}")

    def union(label, ks):
        ks = [k for k in ks if k in R]
        if not ks: return
        s = set().union(*[{g for g, o in R[k].items() if o["accepted"]} for k in ks])
        wr = sorted(g for k in ks for g, o in R[k].items() if o["accepted"] and not o["correct"])
        di = inv(s)
        out["unions"][label] = dict(conditions=ks, invoices=len(di), invoices_excl_exposed=len([g for g in di if g not in EXPOSED]),
                                    invoice_ids=di, wrong_photos=wr)
        print(f"union {label}: {len(di)}/26 (excl. exposed {out['unions'][label]['invoices_excl_exposed']}/23) wrong {wr}")
    union("M4 corrected + M7 raw", ["M4 corrected", "M7 raw"])
    union("M7 raw + M7 corrected", ["M7 raw", "M7 corrected"])
    union("M6 raw + M6 corrected", ["M6 raw", "M6 corrected"])
    union("corrected images: M4 + M7 + M6", ["M4 corrected", "M7 corrected", "M6 corrected"])
    union("all conditions", list(R))
    json.dump(out, open(f"{prefix}.json", "w", encoding="utf-8"), ensure_ascii=False, indent=1)


if __name__ == "__main__":
    main()
