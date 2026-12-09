"""Compare rules v1 (with the widened date window) vs post-hoc rules v2 on the development month (Oct) and the two further months (Aug/Sep).
R5 (buyer tax ID) and R6 (not a tax invoice) apply to both versions."""
import sys, json
sys.path.insert(0, "."); sys.path.insert(0, "data/test")
src = open('analysis2.py').read(); src = src[:src.index('R = {}')]
g = {'__file__': 'analysis2.py', '__name__': 'a2'}; exec(compile(src, 'a2', 'exec'), g)
import rules, test_eval as T
from scipy.stats import beta
lb = lambda k, n: round(float(beta.ppf(.025, k, n - k + 1)) * 100, 1) if k else 0
out = {}
for ver in (1, 2):
    rules.RULES_VERSION = ver; rules.DATE_MONTHS = (1, 12)
    for m, eng in g['ENG'].items():
        for lv in ("Q1", "Q4"):
            L = g['evaluate'](eng, g['LV'][lv]); A = [x for x in L if x['acc']]
            dok = sum(x['ext'].get('date') == x['gt']['date'] for x in L); tok = sum(x['tax_ok'] for x in L)
            out[f"dev v{ver} {m} {lv}"] = dict(accepted=len(A), wrong=sum(not x['money_ok'] for x in A), tax_wrong_acc=sum(not x['tax_ok'] for x in A),
                                               date_acc=dok, taxid_acc=tok)
            print("dev", ver, m, lv, out[f"dev v{ver} {m} {lv}"], flush=True)
    for eng, lab in (("paddle", "M4"), ("typhoon2", "M7")):
        tot_rows = 0; tot_pages = 0; um = []; date_mis = []
        for month, dup in (("sep", {35, 76}), ("aug", set())):
            R, o = T.run(month, eng)
            A = [x for x in o if x["accepted"] and not (x["match"] and x["match"][0] in dup)]
            tot_pages += len(A); tot_rows += len({x["match"][0] for x in A if x["match"]})
            um += [(month, x["page"]) for x in A if not x["match"]]
            date_mis += [(month, x["page"], x["date"], [R[i]["date"] for i in x["match"]]) for x in A if x["match"] and not x["date_ok"]]
        out[f"test v{ver} {lab}"] = dict(pages=tot_pages, invoices=tot_rows, unmatched=um, date_mismatch=date_mis)
        print("test", ver, lab, tot_pages, tot_rows, um, date_mis, flush=True)
json.dump(out, open("./eval_v2.json", "w"), ensure_ascii=False, indent=1)
