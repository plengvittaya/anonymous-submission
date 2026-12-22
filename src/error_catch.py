"""Section 4.3: share of wrong readings the G2 gate sends to review, and an exact paired (McNemar) test of G2
against the M4 confidence gates at equal coverage, also with the confidence gates restricted
to invoices that pass the header rules G0 (added after the main analysis). Usage: python src/error_catch.py
Inputs: data/gate_decisions_dev.csv, data/m4_conf_gates.json (no amounts)."""
import csv, json
from scipy.stats import beta, binomtest

rows = list(csv.DictReader(open("data/gate_decisions_dev.csv")))
conf = json.load(open("data/m4_conf_gates.json"))
lower = lambda k, n: 100 * beta.ppf(0.025, k, n - k + 1)

wrong = [r for r in rows if r["monetary_correct"] == "0"]
print(f"readings {len(rows)}, wrong {len(wrong)}, wrong and rejected by G2 {sum(r['g2_accepted'] == '0' for r in wrong)}")
for lv in ("Q1", "Q2", "Q3", "Q4"):
    for m in ("M1", "M4", "M6", "M7"):
        w = [r for r in wrong if r["level"] == lv and r["recognizer"] == m]
        c = sum(r["g2_accepted"] == "0" for r in w)
        print(f"  {lv} {m}: {c}/{len(w)} rejected, exact lower 95% bound {lower(c, len(w)):.1f}%")

tests = []
for lv in ("Q1", "Q2", "Q3", "Q4"):
    g = {int(r["invoice"]): r for r in rows if r["level"] == lv and r["recognizer"] == "M4"}
    bad = {i for i, r in g.items() if r["monetary_correct"] == "0"}
    acc = {i for i, r in g.items() if r["g2_accepted"] == "1"}
    for key in ("conf", "cmin"):
        top = {x["bill"] for x in sorted(conf[lv]["M4"], key=lambda x: -x[key])[:len(acc)]}
        b, c = len((top - acc) & bad), len((acc - top) & bad)  # wrong invoices accepted by one gate only
        tests.append([lv, key, len(acc), len(bad), b, c, binomtest(c, b + c, 0.5).pvalue])
running = 0
for k, t in enumerate(sorted(tests, key=lambda t: t[-1])):  # Holm
    running = max(running, min(1, t[-1] * (len(tests) - k)))
    t.append(running)
for t in tests:
    print("{} {}: {} accepted, {} wrong in all; wrong accepted by confidence only {}, by G2 only {}; p = {:.2g}, Holm p = {:.2g}".format(*t))

for lv in ("Q1", "Q2", "Q3", "Q4"):  # confidence gates applied only to invoices that passed G0
    ok = {int(r["invoice"]): r["monetary_correct"] == "1" for r in rows if r["level"] == lv and r["recognizer"] == "M4"}
    g0 = [x for x in conf[lv]["M4"] if x["hdr"]]
    n = sum(x["hdr"] and x["sum"] for x in g0)  # coverage of G2
    w = [sum(not ok[x["bill"]] for x in sorted(g0, key=lambda x: -x[key])[:n]) for key in ("conf", "cmin")]
    print(f"{lv} within G0 ({len(g0)} invoices): wrong accepted by mean confidence {w[0]}/{n}, by minimum confidence {w[1]}/{n}")
