"""Table 9 from data/header_only_decisions.csv (no private data needed): accepted invoices, share of all invoices, wrong
accepted invoices, precision and its exact two-sided 95% Clopper-Pearson lower bound, for M4, M7 and either of them.
An invoice accepted by either recognizer counts as wrong if any accepted reading of it is wrong.
Usage: python header_only_table.py [decisions.csv]"""
import sys, os, csv
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "header_only_decisions.csv")
GATES = (("G0", lambda r: r["g0"] == "1"),
         ("Header-only", lambda r: r["g0"] == "1" and r["net_printed"] == "1"),
         ("G2", lambda r: r["g2"] == "1"))


def lower(ok, n):
    return 0.0 if ok == 0 else 100 * float(beta.ppf(0.025, ok, n - ok + 1))


rows = list(csv.DictReader(open(PATH, encoding="utf-8")))
total = len({(r["month"], r["invoice"]) for r in rows})
print(f"{total} invoices")
print(f"{'Gate':<12}{'Recognizer':<12}{'Accepted':>9}{'%':>7}{'Wrong':>7}{'Precision':>11}{'95% LB':>8}")
for gate, accept in GATES:
    for name, engines in (("M4", ("M4",)), ("M7", ("M7",)), ("M4 or M7", ("M4", "M7"))):
        verdict = {}
        for r in rows:
            if r["recognizer"] in engines and accept(r):
                key = (r["month"], r["invoice"]); verdict[key] = verdict.get(key, True) and r["header_correct"] == "1"
        n = len(verdict); ok = sum(verdict.values())
        print(f"{gate:<12}{name:<12}{n:>9}{100 * n / total:>7.1f}{n - ok:>7}{100 * ok / n:>11.1f}{lower(ok, n):>8.1f}")
