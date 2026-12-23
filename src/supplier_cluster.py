"""Lower 95% bounds of gate precision that allow for several invoices from one supplier.
Reads only data/supplier_clusters.csv: accepted and wrong invoices per supplier cluster, ranked by size within each gate and
recognizer (the rank is not a supplier code and does not refer to the same supplier in two blocks). All bounds are exact
two-sided 95% Clopper-Pearson lower bounds, in %:
  invoice   every accepted invoice counted as independent (for comparison)
  supplier  supplier as the unit: share of suppliers with no wrong accepted invoice
  rho = x   design effect: deff = 1 + (sum(m^2)/sum(m) - 1) * rho, n_eff = n / deff, same precision with n_eff invoices
  rho = 1   worst case, where n_eff is the Kish effective size sum(m)^2 / sum(m^2)
Then the exact sign-flip test of G2 against the M4 confidence gates with the supplier as the unit (Section 4.3.2).
Usage: python supplier_cluster.py [supplier_clusters.csv]"""
import sys, os, csv
from scipy.stats import beta

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "..", "data", "supplier_clusters.csv")
# Intraclass correlation of the correct/wrong reading indicator by supplier: one-way ANOVA estimator, floored at 0, over all
# invoices of a recognizer, accepted or not. It was computed from the private per-supplier data and cannot be derived from
# the public files. For "M4 or M7" the larger of the two values is used.
RHO = {"header": {"M4": 0.3275, "M7": 0.1262},   # net, VAT and total read correctly; 192 invoices, 37 suppliers
       "items": {"M4": 0.2798, "M7": 0.6022}}    # the same and all item amounts; 78 October invoices (Q1), 25 suppliers


def lower(ok, n):                # n may be a non-integer effective size
    return 0.0 if ok <= 0 else 100 * float(beta.ppf(0.025, ok, n - ok + 1))


blocks = {}
for r in csv.DictReader(open(PATH, encoding="utf-8")):
    blocks.setdefault((r["gate"], r["recognizer"]), []).append((int(r["accepted"]), int(r["wrong"])))
for (gate, name), clusters in blocks.items():
    n = sum(m for m, _ in clusters); wrong = sum(w for _, w in clusters); k = len(clusters); bad = sum(w > 0 for _, w in clusters)
    size = sum(m * m for m, _ in clusters) / n    # sum(m^2) / sum(m)
    print(f"{gate}, {name}: {n} accepted, {wrong} wrong, {k} suppliers, {bad} with a wrong invoice, Kish effective size {n / size:.1f}")
    print(f"  invoice       lower bound {lower(n - wrong, n):5.1f}")
    print(f"  supplier      lower bound {lower(k - bad, k):5.1f}")
    engines = name.split(" or ")
    for label, rho in [(key, max(v[e] for e in engines)) for key, v in RHO.items()] + [("worst", 1.0)]:
        n_eff = n / (1 + (size - 1) * rho)
        print(f"  rho = {rho:.4f}  lower bound {lower(n_eff * (n - wrong) / n, n_eff):5.1f}  (n_eff {n_eff:.1f}, {label})")

# October, M4: suppliers with at least one wrong invoice that the confidence gate accepted. G2 accepted none, so every
# supplier difference has the same sign and the exact two-sided sign-flip p value is 2 / 2^s. Counts from the private data.
SUPPLIERS = {("Q1", "mean"): 9, ("Q1", "min"): 10, ("Q2", "mean"): 6, ("Q2", "min"): 8,
             ("Q3", "mean"): 3, ("Q3", "min"): 5, ("Q4", "mean"): 8, ("Q4", "min"): 9}
running = 0
for i, ((level, gate), s) in enumerate(sorted(SUPPLIERS.items(), key=lambda x: -x[1])):   # smallest p first, Holm
    p = 2 * 0.5 ** s; running = max(running, min(1, (len(SUPPLIERS) - i) * p))
    print(f"H3 {level}, {gate} confidence: {s} suppliers, p = {p:.4f}, Holm p = {running:.3f}")
