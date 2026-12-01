"""M7 (Typhoon OCR 2, temperature 0) token-log-probability gates vs the rule gate G2, and run-to-run variation.
Inputs: ocr_typhoon2_lp2_r1/, ocr_typhoon2_lp2_r2/ (Q1) and q/Q4/ocr_typhoon2_lp/ (Q4), written by run_typhoon2_lp.py.
Output: lp_gate.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
src = open(f"{HERE}/analysis2.py", encoding="utf-8").read(); src = src[:src.index("R = {}")]
g = {"__file__": f"{HERE}/analysis2.py", "__name__": "a2"}; exec(compile(src, "a2", "exec"), g)
E, lb, evaluate = g["E"], g["lb"], g["evaluate"]
VER = int(os.environ.get("RULES_VERSION", "1")); g["rules"].RULES_VERSION = VER

def pages(b):
    return [p for p in b["pages"] if not (len(b["pages"]) > 1 and "ซ้ำ" in b["note"] and p != b["pages"][0])]

def lp(root, eng, b):
    recs = [json.load(open(f"{root}/ocr_{eng}/p{p:02d}.json", encoding="utf-8")) for p in pages(b)]
    m = [r["lp_mean"] for r in recs if r.get("lp_mean") is not None]; n = [r["lp_min"] for r in recs if r.get("lp_min") is not None]
    return (min(m) if m else None), (min(n) if n else None)

def same_cov(L, key, k):
    ranked = sorted([x for x in L if x[key] is not None], key=lambda x: -x[key])[:k]
    w = sum(not x["money_ok"] for x in ranked)
    return dict(accepted=len(ranked), wrong=w, wrong_pct=round(100 * w / len(ranked), 1) if ranked else None)

R = {}
for lv, root, eng in (("Q1", HERE, "typhoon2_lp2_r1"), ("Q4", f"{HERE}/q/Q4", "typhoon2_lp2")):
    if not os.path.isdir(f"{root}/ocr_{eng}"): print("missing", root, eng); continue
    L = evaluate(eng, root)
    for x, b in zip(L, E.B): x["lp_mean"], x["lp_min"] = lp(root, eng, b)
    A = [x for x in L if x["acc"]]; k = len(A); c = sum(x["money_ok"] for x in A)
    R[lv] = dict(G2=dict(accepted=k, wrong=k - c, lb=round(lb(c, k) * 100, 1)),
                 conf_mean=same_cov(L, "lp_mean", k), conf_min=same_cov(L, "lp_min", k),
                 money_ok_all=sum(x["money_ok"] for x in L), n=len(L))
    # threshold sweep: precision of lp_mean gate at several coverages
    sweep = {}
    for cov in (0.25, 0.5, 0.75):
        kk = max(1, round(cov * len(L))); sweep[cov] = same_cov(L, "lp_mean", kk)
    R[lv]["lp_mean_sweep"] = sweep
    print(lv, json.dumps(R[lv], ensure_ascii=False), flush=True)

# run-to-run variation (Q1, two deterministic runs)
d1, d2 = f"{HERE}/ocr_typhoon2_lp2_r1", f"{HERE}/ocr_{os.environ.get('R2', 'typhoon2_lp2_r2')}"
if os.path.isdir(d1) and os.path.isdir(d2):
    ps = sorted(set(os.listdir(d1)) & set(os.listdir(d2)))
    same_text = sum(json.load(open(f"{d1}/{p}", encoding="utf-8"))["text"] == json.load(open(f"{d2}/{p}", encoding="utf-8"))["text"] for p in ps)
    L1, L2 = evaluate("typhoon2_lp2_r1", HERE), evaluate(os.environ.get("R2", "typhoon2_lp2_r2"), HERE)
    keys = ("date", "taxid", "base", "vat", "total")
    same_hdr = sum(all(a["ext"].get(q) == b["ext"].get(q) for q in keys) for a, b in zip(L1, L2))
    same_gate = sum(a["acc"] == b["acc"] for a, b in zip(L1, L2))
    R["run_to_run"] = dict(pages=len(ps), identical_text=same_text, invoices=len(L1), identical_header=same_hdr, identical_gate_decision=same_gate,
                           r2_G2_accepted=sum(x["acc"] for x in L2), r2_G2_wrong=sum(x["acc"] and not x["money_ok"] for x in L2))
    print("run_to_run", R["run_to_run"], flush=True)
json.dump(R, open(f"{HERE}/lp_gate_v{VER}.json", "w"), ensure_ascii=False, indent=1)
