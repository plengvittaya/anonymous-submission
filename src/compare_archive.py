"""Rerun sanity check: compare new ocr_paddle (Q1) with archived ocr_paddle from ocr_200dpi.tgz (text, conf, boxes)."""
import json, glob, os, sys
new, old = sys.argv[1], sys.argv[2]
n = same_text = same_all = 0; diffs = []
for f in sorted(glob.glob(f"{old}/p*.json")):
    g = os.path.join(new, os.path.basename(f))
    if not os.path.exists(g): diffs.append((os.path.basename(f), "missing")); continue
    a, b = json.load(open(g)), json.load(open(f)); n += 1
    ta, tb = [l["text"] for l in a["lines"]], [l["text"] for l in b["lines"]]
    st = ta == tb; same_text += st
    sa = st and all(abs(x["conf"] - y["conf"]) < 1e-6 and x["box"] == y["box"] for x, y in zip(a["lines"], b["lines"]))
    same_all += sa
    if not st: diffs.append((os.path.basename(f), len(ta), len(tb), sum(x != y for x, y in zip(ta, tb))))
print(dict(pages_compared=n, identical_text=same_text, identical_text_conf_boxes=same_all, diffs=diffs))
