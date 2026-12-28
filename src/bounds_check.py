"""Exact bounds and power numbers quoted in the manuscript (Table 5, Sections 4.4, 5.1 and 5.3, and Section S8).
No data needed: every input is a count reported in the paper. Usage: python bounds_check.py"""
from math import ceil, log
from scipy.stats import beta, binomtest

def lower(n_ok, n):  # exact two-sided 95% Clopper-Pearson lower bound of precision, in %
    return 100 * beta.ppf(0.025, n_ok, n - n_ok + 1)

print("G2 with zero errors: n accepted -> lower bound of precision (%), upper bound of error (%)")
for label, n in [("Table 5 range", 20), ("Table 5 range", 51), ("Aug+Sep M4", 41), ("Aug+Sep M7", 59),
                 ("v2 M4", 46), ("v2 M7", 72), ("pooled 3 months M4", 73), ("pooled 3 months M7", 105),
                 ("pooled union", 123)]:
    lb = lower(n, n); print(f"  {label:20s} n={n:3d}  LB={lb:.1f}  UB_error={100 - lb:.1f}")

n_needed = ceil(log(0.025) / log(0.95))  # smallest n with 0 errors whose upper bound is below 5%
print(f"error-free acceptances needed for an upper bound below 5%: {n_needed} (check: {100 - lower(n_needed, n_needed):.2f}%)")

print("H1, exact McNemar with no invoice losing: gains -> two-sided p")
for k in (5, 6):
    print(f"  {k} gains, 0 losses: p = {binomtest(k, k, 0.5).pvalue:.4f}")
print(f"invoices expected to give 6 gains at the observed rate 5/78: {6 / (5 / 78):.0f}")
