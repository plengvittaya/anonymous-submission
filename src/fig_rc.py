"""Figure 4 (with exact 95% CIs on the rule gates): risk-coverage of PaddleOCR confidence gates vs rule gates (M4, Q1 and Q4). Input: gates.json written by gate_eval.py. Usage: python fig_rc.py [gates.json] [out.png] [gate_decisions_dev.csv]"""
import csv, json, sys, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from scipy.stats import beta
def cp(k, n):  # exact two-sided 95% Clopper-Pearson interval, in %
    return 100 * (beta.ppf(0.025, k, n - k + 1) if k else 0.0), 100 * (beta.ppf(0.975, k + 1, n - k) if k < n else 1.0)
d = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "gates.json"))
dec = {(r["level"], int(r["invoice"])): r["monetary_correct"] == "1"  # net, VAT, total and all item amounts correct
       for r in csv.DictReader(open(sys.argv[3] if len(sys.argv) > 3 else "data/gate_decisions_dev.csv")) if r["recognizer"] == "M4"}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 6})
fig, axes = plt.subplots(1, 2, figsize=(3.4, 2.05), dpi=300, sharey=True)
for ax, lv in zip(axes, ("Q1", "Q4")):
    L = d[lv]["M4"]; n = len(L); wrong = lambda x, lv=lv: not dec[lv, x["bill"]]
    for key, col, lab in (("conf", "#7f7f7f", "Mean-confidence gate"), ("cmin", "#bdbdbd", "Min-confidence gate")):
        r = sorted([x for x in L if x[key] is not None], key=lambda x: -x[key]); xs, ys = [], []; w = 0
        for k, x in enumerate(r, 1):
            w += wrong(x); xs.append(100 * k / n); ys.append(100 * w / k)
        ax.plot(xs, ys, color=col, lw=0.8, label=lab)
    for sel, m, col, lab in ((lambda x: x["hdr"], "s", "#2b4c6f", "G0: R1–R3, R5, R6"), (lambda x: x["sum"], "^", "#c0504d", "G1: R4 sum-check"),
                             (lambda x: x["hdr"] and x["sum"], "o", "#2e7d32", "G2: R1–R6")):
        A = [x for x in L if sel(x)]
        k = sum(wrong(x) for x in A); lo, hi = cp(k, len(A)); x0, y0 = 100 * len(A) / n, 100 * k / len(A)
        ax.errorbar(x0, y0, yerr=[[y0 - lo], [hi - y0]], fmt=m, color=col, ms=4, lw=0.7, capsize=1.5, label=lab, zorder=5)
    ax.set_title(f"M4, {lv}", fontsize=6.5); ax.set_xlim(0, 100); ax.set_ylim(-5, 105); ax.set_xlabel("Coverage (%)")
    ax.grid(alpha=0.3, lw=0.4); ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Error rate of accepted (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=3, fontsize=5, frameon=False, bbox_to_anchor=(0.5, -0.01), handlelength=1.6, columnspacing=1.0)
fig.tight_layout(rect=(0, 0.09, 1, 1))
plt.savefig(sys.argv[2] if len(sys.argv) > 2 else "fig4_risk_coverage.png", dpi=300); print("ok")
