"""Level-A analyses + M7 (Typhoon OCR 2, local) evaluation. Output: level_a.json"""
import sys, os, json, random
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import eval2 as E, eval_items as EI
from scipy.stats import beta, binomtest
LEVELS = {"Q1": (HERE, "/tmp/p200"), "Q2": (f"{HERE}/q/Q2", "/tmp/q/Q2"), "Q3": (f"{HERE}/q/Q3", "/tmp/q/Q3"), "Q4": (f"{HERE}/q/Q4", "/tmp/q/Q4")}
def cp_low(k, n, a=0.05):
    return 0.0 if k == 0 or n == 0 else float(beta.ppf(a / 2, k, n - k + 1))

G = json.load(open(f"{HERE}/gates.json"))
ok = lambda x: bool(x["money"] and x["amt_ok"])
OUT = {}

# ---------- 1. accuracy per level incl. M7, with bootstrap CIs on Q1 ----------
acc = {}; per_bill_q1 = {}
for lv, (root, img) in LEVELS.items():
    E.ROOT, E.IMG_DIR = root, img
    rows = E.run(("M4", "M6", "M7")) if lv == "Q1" else E.run(("M7",))
    it7 = EI.run("typhoon2")
    rs = [r["M7"] for r in rows]
    tp = sum(x["tp"] for x in rs); npred = sum(x["np"] for x in rs); ng = sum(x["ng"] for x in rs)
    nr = sum(x["n_ref"] for x in it7); np_ = sum(x["n_pred"] for x in it7); nm = sum(x["n_match"] for x in it7)
    acc[lv] = dict(doc=sum(x["doc"] for x in rs) / 78, taxid=sum(bool(x["taxid"]) for x in rs) / 78,
                   code_p=tp / max(npred, 1), code_r=tp / max(ng, 1), code_f1=2 * tp / max(npred + ng, 1),
                   codes_ok=sum(x["codes_ok"] for x in rs) / 78, item_f1=2 * nm / max(nr + np_, 1),
                   items_ok=sum(x["all_ok"] for x in it7) / 78, sec=sum(x["sec"] for x in rs) / 78)
    if lv == "Q1":
        its = {"M4": EI.run("paddle"), "M6": EI.run("typhoon"), "M7": it7}
        for m in ("M4", "M6", "M7"):
            per_bill_q1[m] = [(r[m]["tp"], r[m]["np"], r[m]["ng"], i["n_match"], i["n_pred"], i["n_ref"]) for r, i in zip(rows, its[m])]
    print(lv, "M7", {k: round(v, 3) for k, v in acc[lv].items()}, flush=True)
OUT["m7_accuracy"] = acc

random.seed(42); boot = {}
for m, L in per_bill_q1.items():
    cf, itf = [], []
    for _ in range(2000):
        s = [random.choice(L) for _ in L]
        cf.append(2 * sum(x[0] for x in s) / max(sum(x[1] + x[2] for x in s), 1))
        itf.append(2 * sum(x[3] for x in s) / max(sum(x[4] + x[5] for x in s), 1))
    cf.sort(); itf.sort()
    boot[m] = dict(code_f1_ci=(cf[50], cf[1949]), item_f1_ci=(itf[50], itf[1949]))
OUT["bootstrap_q1"] = boot; print("bootstrap", boot)

# ---------- 2. G2 per engine/level incl. M7 ----------
g2 = {}
for lv in G:
    for k in G[lv]:
        L = G[lv][k]; A = [x for x in L if x["hdr"] and x["sum"]]; c = sum(ok(x) for x in A)
        allok = sum(ok(x) for x in L)
        g2[f"{lv} {k}"] = dict(n=len(A), money_ok=c, lb=cp_low(c, len(A)), full=sum(x["full"] for x in A),
                              recall=c / max(allok, 1), money_correct_total=allok)
OUT["g2"] = g2

# ---------- 3. stratified by invoice type ----------
def stratum(x):
    if x["kind"] == "POS": return "POS (no item table)"
    return "1 item" if x["n_ref"] == 1 else "2+ items"
strat = {}
for lv in ("Q1", "Q4"):
    for k in ("M4", "M6", "M7"):
        for s in ("POS (no item table)", "1 item", "2+ items"):
            L = [x for x in G[lv][k] if stratum(x) == s]; A = [x for x in L if x["hdr"] and x["sum"]]
            strat[f"{lv} {k} {s}"] = dict(n=len(L), accepted=len(A), money_ok=sum(ok(x) for x in A),
                                         g0_wrong=sum(not ok(x) for x in L if x["hdr"]), g1_wrong=sum(not ok(x) for x in L if x["sum"]))
OUT["strata"] = strat

# ---------- 4. alternative gates ----------
def agree(a, b):
    ea, eb = a["ext"], b["ext"]
    if None in (ea["total"], eb["total"], ea["vat"], eb["vat"]): return False
    return all(abs((ea[f] or 0) - (eb[f] or 0)) < 0.01 for f in ("base", "vat", "total")) and a["amts"] == b["amts"] and len(a["amts"]) > 0
alt = {}
for lv in G:
    M4, M6, M7 = G[lv]["M4"], G[lv]["M6"], G[lv]["M7"]
    def rep(name, acc_list, truth):
        A = [t for a, t in zip(acc_list, truth) if a]; c = sum(ok(t) for t in A)
        alt[f"{lv} {name}"] = dict(n=len(A), money_ok=c, err=len(A) - c, lb=cp_low(c, len(A)))
    g2m4 = [x["hdr"] and x["sum"] for x in M4]; n = sum(g2m4)
    for nm, key in (("conf-mean", "conf"), ("conf-min", "cmin")):
        order = sorted(range(78), key=lambda i: -(M4[i][key] or 0))[:n]
        rep(f"M4 {nm} @G2-coverage", [i in order for i in range(78)], M4)
    rep("M4 G2", g2m4, M4)
    rep("agree M4~M7 (accept M7)", [agree(a, b) for a, b in zip(M4, M7)], M7)
    rep("agree M6~M7 (accept M7)", [agree(a, b) for a, b in zip(M6, M7)], M7)
    rep("M7 G2", [x["hdr"] and x["sum"] for x in M7], M7)
    rep("M7 G2 or agree M4~M7", [(x["hdr"] and x["sum"]) or agree(a, x) for a, x in zip(M4, M7)], M7)
OUT["alt_gates"] = alt
for k, v in alt.items(): print(k, v)

# ---------- 5. rejected invoices: which rules failed ----------
rej = {}
for lv in ("Q1", "Q4"):
    for k in ("M4", "M6", "M7"):
        L = G[lv][k]; R = [x for x in L if not (x["hdr"] and x["sum"])]
        cnt = {"R1 tax ID": 0, "R2/R3 VAT-total": 0, "R4 date": 0, "R5 sum-check": 0}
        for x in R:
            fs = " ".join(x["fails"])
            if "เลขผู้เสียภาษี" in fs: cnt["R1 tax ID"] += 1
            if "ยอดรวม" in fs or "VAT" in fs: cnt["R2/R3 VAT-total"] += 1
            if "วันที่" in fs: cnt["R4 date"] += 1
            if not x["sum"]: cnt["R5 sum-check"] += 1
        rej[f"{lv} {k}"] = dict(rejected=len(R), rejected_but_money_ok=sum(ok(x) for x in R), only_R1=sum(1 for x in R if x["sum"] and len(x["fails"]) == 1 and "เลขผู้เสียภาษี" in x["fails"][0]), **cnt)
OUT["rejected"] = rej
for k, v in rej.items(): print(k, v)

# ---------- 6. quality effect: exact McNemar Q1 vs Q4 (monetary correct) ----------
mc = {}
for k in ("M1", "M4", "M6", "M7"):
    a = [ok(x) for x in G["Q1"][k]]; b = [ok(x) for x in G["Q4"][k]]
    n01, n10, p = E.mcnemar(a, b); mc[k] = dict(q1_only=n01, q4_only=n10, p=p)
OUT["mcnemar_q1_q4"] = mc; print(mc)
json.dump(OUT, open(f"{HERE}/level_a.json", "w"), ensure_ascii=False, indent=1, default=float)
