"""Selection with guaranteed risk (Geifman & El-Yaniv, 2017) on PaddleOCR (M4) confidence scores,
compared with G2. Input: data/m4_conf_gates.json (per-invoice M4 gate fields, no amounts).
Usage: python src/sgr_check.py data/m4_conf_gates.json
Upper bounds are Clopper-Pearson, two-sided 95% (upper tail 0.025), as in the paper."""
import json, math, sys
g = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "gates.json"))
def bcdf(k, n, p): return sum(math.comb(n, i) * p**i * (1 - p)**(n - i) for i in range(k + 1))
def ub(k, n, d=0.025):
    if k >= n: return 1.0
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        lo, hi = (mid, hi) if bcdf(k, n, mid) > d else (lo, mid)
    return hi
for q in ("Q1", "Q2", "Q3", "Q4"):
    L = g[q]["M4"]; wrong = lambda x: not x["amt_ok"]
    A = [x for x in L if x["hdr"] and x["sum"]]
    row = [f"{q} G2: {len(A)} accepted, {sum(map(wrong, A))} wrong, upper bound {100*ub(sum(map(wrong, A)), len(A)):.1f}%"]
    for key in ("conf", "cmin"):
        r = sorted([x for x in L if x[key] is not None], key=lambda x: -x[key])
        first = next((k for k, x in enumerate(r, 1) if wrong(x)), None)
        res = []
        for target in (0.05, 0.10, 0.20):
            best = w = 0; bw = 0
            for k, x in enumerate(r, 1):
                w += wrong(x)
                if ub(w, k) <= target: best, bw = k, w
            res.append(f"{int(target*100)}%: {best} (wrong {bw})")
        row.append(f"{key}: first wrong at rank {first}; SGR " + ", ".join(res))
    print(" | ".join(row))
