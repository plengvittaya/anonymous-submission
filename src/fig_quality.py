"""Figure 3: accuracy by image-quality level (header accuracy, code F1, item F1) with 95% intervals.
Input: accuracy_by_level.csv (level, metric, recognizer, value, low, high in %). Usage: python fig_quality.py [accuracy_by_level.csv] [out.png]"""
import csv, sys, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
rows = list(csv.DictReader(open(sys.argv[1] if len(sys.argv) > 1 else "data/accuracy_by_level.csv")))
levels = ["Q1", "Q2", "Q3", "Q4"]
style = {"M1": ("Tesseract (M1)", "#7f7f7f", "s", ":"), "M4": ("PaddleOCR pipeline (M4)", "#2b4c6f", "o", "-"),
         "M6": ("Typhoon OCR 1.5 (M6)", "#2e7d32", "^", "--"), "M7": ("Typhoon OCR 2 (M7)", "#c0504d", "D", "-.")}
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 7})
fig, axes = plt.subplots(1, 3, figsize=(6.0, 2.25), dpi=300, sharey=True)
for ax, (metric, title) in zip(axes, (("header", "(a) Header accuracy"), ("code F1", "(b) Product-code F1"), ("item F1", "(c) Line-item F1"))):
    for j, (m, (lab, col, mk, ls)) in enumerate(style.items()):
        r = {x["level"]: x for x in rows if x["metric"] == metric and x["recognizer"] == m}
        y = [float(r[q]["value"]) for q in levels]
        e = [[float(r[q]["value"]) - float(r[q]["low"]) for q in levels], [float(r[q]["high"]) - float(r[q]["value"]) for q in levels]]
        ax.errorbar([i + (j - 1.5) * 0.11 for i in range(4)], y, yerr=e, label=lab, color=col, marker=mk, ls=ls, ms=3.2, lw=1.0, elinewidth=0.6, capsize=1.3)
    ax.set_title(title, fontsize=7.5); ax.set_xticks(range(4), levels); ax.set_ylim(0, 100); ax.set_xlabel("Image-quality level")
    ax.grid(axis="y", alpha=0.3, lw=0.4); ax.spines[["top", "right"]].set_visible(False)
axes[0].set_ylabel("Accuracy or F1 (%)")
h, l = axes[0].get_legend_handles_labels()
fig.legend(h, l, loc="lower center", ncol=4, fontsize=6.5, frameon=False, handlelength=2.6, columnspacing=1.4)
fig.tight_layout(rect=(0, 0.08, 1, 1)); fig.savefig(sys.argv[2] if len(sys.argv) > 2 else "Figure3.png", dpi=300)
