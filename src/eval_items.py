import sys, os, json, re
from difflib import SequenceMatcher
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eval2 as E, items as I

def ref_items(b):
    return [dict(code=c.rstrip("?"), desc=d, qty=q, unit=u, price=p, amount=a) for c, d, q, u, p, disc, a in b["items"] if a and a > 0]

def sim(a, b):
    n = lambda s: re.sub(r"[\s\"'.*]", "", (s or "").upper())
    return SequenceMatcher(None, n(a), n(b)).ratio()

def run(eng):
    out = []
    for i, b in enumerate(E.B):
        txt = "\n".join(E.load(eng, p)[0] for p in b["pages"] if not (len(b["pages"]) > 1 and "ซ้ำ" in b["note"] and p != b["pages"][0]))
        its, unsure = I.extract(txt)
        its, _ = I.reconcile(its, b["total"], b["base"])
        ref = ref_items(b); used = set(); m = []
        for r in ref:
            k = next((j for j, x in enumerate(its) if j not in used and abs(x["amount"] - r["amount"]) < 0.015), None)
            if k is not None: used.add(k); m.append((r, its[k]))
        s = sum(x["amount"] for x in its)
        sum_ok = bool(its) and (abs(s - b["total"]) < 0.06 or abs(s - b["base"]) < 0.06)
        out.append(dict(bill=i + 1, pages=",".join(map(str, b["pages"])), seller=b["seller"], n_ref=len(ref), n_pred=len(its), n_match=len(m),
                        qty_ok=sum(abs(r["qty"] - x["qty"]) < 0.001 for r, x in m), price_ok=sum(abs(r["price"] - x["price"]) < 0.015 for r, x in m),
                        desc_sim=[sim(r["desc"], x["desc"]) for r, x in m], sum_ok=sum_ok,
                        all_ok=(len(m) == len(ref) == len(its)), pred=its, unsure=unsure))
    return out

if __name__ == "__main__":
    res = {}
    for k, eng in (("M1", "tess"), ("M2", "easy"), ("M4", "paddle"), ("M6", "typhoon")):
        r = run(eng); res[k] = r
        nr = sum(x["n_ref"] for x in r); np_ = sum(x["n_pred"] for x in r); nm = sum(x["n_match"] for x in r)
        sims = [s for x in r for s in x["desc_sim"]]
        print(k, "ref", nr, "pred", np_, "match", nm, "P %.3f R %.3f" % (nm / max(np_, 1), nm / nr),
              "qty %.3f price %.3f" % (sum(x["qty_ok"] for x in r) / max(nm, 1), sum(x["price_ok"] for x in r) / max(nm, 1)),
              "desc sim %.3f" % (sum(sims) / max(len(sims), 1)), "bill all items %d/78" % sum(x["all_ok"] for x in r), "sum_ok %d" % sum(x["sum_ok"] for x in r))
    json.dump(res, open(f"{HERE}/items_rows.json", "w"), ensure_ascii=False)
