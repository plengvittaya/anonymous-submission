"""Supplier master-list (leave-one-out), tolerance sensitivity, error taxonomy, strict item metrics.
Uses OCR text only (no re-run of engines). Output analysis2.json"""
import sys, os, json
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eval2 as E, items as I, rules
from eval_items import ref_items
from scipy.stats import beta

LV = {"Q1": HERE, "Q2": f"{HERE}/q/Q2", "Q3": f"{HERE}/q/Q3", "Q4": f"{HERE}/q/Q4"}
ENG = {"M4": "paddle", "M6": "typhoon", "M7": "typhoon2"}
lb = lambda k, n: 0.0 if k == 0 or n == 0 else float(beta.ppf(.025, k, n - k + 1))
eq = lambda a, b: a is not None and b is not None and abs(a - b) < 0.015
GT_TAX = [b["taxid"].rstrip("?") for b in E.B]

def text(eng, b):
    ps = [p for p in b["pages"] if not (len(b["pages"]) > 1 and "ซ้ำ" in b["note"] and p != b["pages"][0])]
    return "\n".join(E.load(eng, p)[0] for p in ps)

def evaluate(eng, root, vat_tol=0.06, sum_tol=0.06, master=False):
    E.ROOT = root; rules.VAT_TOL = vat_tol; I.SUM_TOL = sum_tol
    out = []
    for i, b in enumerate(E.B):
        t = text(eng, b); f = rules.extract(t)
        tax = f.get("taxid"); tax_ok_rule = rules.taxid_valid(tax); recovered = False
        if master and not tax_ok_rule:
            known = {x for j, x in enumerate(GT_TAX) if j != i and rules.taxid_valid(x)}   # suppliers seen in OTHER invoices
            cand = [k for k in known if tax and len(tax) == 13 and sum(a != c for a, c in zip(tax, k)) <= 2]
            if len(cand) == 1: tax, tax_ok_rule, recovered = cand[0], True, True
        hdr = tax_ok_rule and f.get("total") is not None and f.get("vat") is not None and bool(f.get("date")) and (not rules.RULE_R5 or bool(f.get("buyer"))) and not (rules.RULE_R6 and f.get("notti"))
        its, _ = I.extract(t); sum_ok = False
        for tg in [x for x in (f.get("total"), f.get("base")) if x is not None]:
            its2, ok = I.reconcile(its, tg, tg)
            if ok and its: its, sum_ok = its2, True; break
        ref = ref_items(b); used = set(); m = []
        for r in ref:
            k = next((j for j, x in enumerate(its) if j not in used and abs(x["amount"] - r["amount"]) < 0.015), None)
            if k is not None: used.add(k); m.append((r, its[k]))
        amt_ok = len(m) == len(ref) == len(its)
        money = eq(f.get("total"), b["total"]) and eq(f.get("vat"), b["vat"]) and eq(f.get("base"), b["base"])
        out.append(dict(acc=hdr and sum_ok, money_ok=money and amt_ok, tax_ok=tax == GT_TAX[i], recovered=recovered,
                        ext=f, gt=dict(total=b["total"], vat=b["vat"], date=b["date"], taxid=GT_TAX[i]),
                        n_ref=len(ref), n_pred=len(its), n_match=len(m),
                        qty_ok=sum(abs(r["qty"] - x["qty"]) < 0.001 for r, x in m), price_ok=sum(abs(r["price"] - x["price"]) < 0.015 for r, x in m)))
    rules.VAT_TOL = 0.06; I.SUM_TOL = 0.06
    return out

def summ(L):
    A = [x for x in L if x["acc"]]; c = sum(x["money_ok"] for x in A)
    return dict(accepted=len(A), wrong=len(A) - c, lb=round(lb(c, len(A)) * 100, 1), tax_wrong=sum(not x["tax_ok"] for x in A),
                recovered=sum(x["recovered"] for x in A))

R = {}
# 1. supplier master list
for lv, root in LV.items():
    for m, eng in ENG.items():
        R[f"master {lv} {m} base"] = summ(evaluate(eng, root))
        R[f"master {lv} {m} +master"] = summ(evaluate(eng, root, master=True))
        print(lv, m, R[f"master {lv} {m} base"], R[f"master {lv} {m} +master"], flush=True)
print("suppliers seen only once:", sum(1 for t in GT_TAX if GT_TAX.count(t) == 1), "of", len(set(GT_TAX)))
R["suppliers_once"] = sum(1 for t in GT_TAX if GT_TAX.count(t) == 1); R["suppliers"] = len(set(GT_TAX))

# 2. tolerance sensitivity (one factor at a time), Q1 and Q4
for lv in ("Q1", "Q4"):
    for m, eng in ENG.items():
        for vt in (0.02, 0.06, 0.20, 1.00):
            R[f"tol {lv} {m} vat={vt}"] = summ(evaluate(eng, LV[lv], vat_tol=vt))
        for st in (0.01, 0.06, 0.50, 1.00):
            R[f"tol {lv} {m} sum={st}"] = summ(evaluate(eng, LV[lv], sum_tol=st))
for k, v in R.items():
    if k.startswith("tol"): print(k, v)

# 3. error taxonomy (Q1, monetary/tax/date fields)
def kind(e, g):
    if e is None: return "not found"
    a, b = f"{e:.2f}", f"{g:.2f}"
    if len(a) == len(b):
        d = [i for i in range(len(a)) if a[i] != b[i]]
        if len(d) == 1: return "single-digit substitution"
        if len(d) == 2 and a[d[0]] == b[d[1]] and a[d[1]] == b[d[0]]: return "transposition"
    if abs(e / g - 10) < 0.01 or abs(e / g - 0.1) < 0.001 or abs(e / g - 100) < 0.1 or abs(e / g - 0.01) < 0.0001: return "decimal/magnitude"
    return "wrong number (other)"
tax = {}
for m, eng in ENG.items():
    L = evaluate(eng, HERE); c = Counter()
    for x in L:
        for fld in ("total", "vat"):
            if not eq(x["ext"].get(fld), x["gt"][fld]): c[f"{fld}: {kind(x['ext'].get(fld), x['gt'][fld])}"] += 1
        if x["ext"].get("date") != x["gt"]["date"]: c["date: " + ("not found" if not x["ext"].get("date") else "wrong")] += 1
        if not x["tax_ok"]: c["tax ID: " + ("not found" if not x["ext"].get("taxid") else "checksum-invalid" if not rules.taxid_valid(x["ext"].get("taxid")) else "valid but wrong")] += 1
        if x["n_match"] < x["n_ref"]: c["items: missed"] += x["n_ref"] - x["n_match"]
        if x["n_pred"] > x["n_match"]: c["items: spurious"] += x["n_pred"] - x["n_match"]
    nm = sum(x["n_match"] for x in L)
    tax[m] = dict(errors=dict(c), qty_acc=sum(x["qty_ok"] for x in L) / max(nm, 1), price_acc=sum(x["price_ok"] for x in L) / max(nm, 1), matched=nm)
    print(m, tax[m])
R["taxonomy_q1"] = tax
json.dump(R, open(f"{HERE}/analysis2.json", "w"), ensure_ascii=False, indent=1)
