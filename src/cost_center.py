"""Section S8 of the Supplementary Material: coverage of the two further months by cost center (rules v2; set RULES_VERSION=1 for the gate G2 of Section 4.6). Report rows matched to a scanned page by either recognizer;
share of rows and of net value accepted by G2, overall and per site. Two September rows also filed in October are excluded."""
import os, sys
from collections import defaultdict
import rules; rules.RULES_VERSION = int(os.environ.get("RULES_VERSION", 2)); rules.DATE_MONTHS = (1, 12)
import test_eval as T
res = {}
for eng in ("typhoon2", "paddle"):
    acc, found, rep = set(), set(), {}
    for month, dup in (("sep", {35, 76}), ("aug", set())):
        R, out = T.run(month, eng)
        for i, r in enumerate(R): rep[(month, i)] = r
        for x in out:
            for i in x["match"]:
                if i in dup: continue
                found.add((month, i))
                if x["accepted"]: acc.add((month, i))
    res[eng] = (acc, found, rep)
acc7, f7, rep = res["typhoon2"]; acc4, f4, _ = res["paddle"]
matched = f7 | f4
val = lambda S: sum(rep[k]["base"] for k in S)
print("matched rows", len(matched))
for name, acc in (("M7", acc7), ("M4", acc4)):
    a = acc & matched; print(name, "accepted", len(a), "value share %.0f%%" % (100 * val(a) / val(matched)))
site = defaultdict(lambda: [0, 0, 0.0, 0.0])
for k in matched:
    s = rep[k]["site"]; site[s][0] += 1; site[s][2] += rep[k]["base"]
    if k in acc7: site[s][1] += 1; site[s][3] += rep[k]["base"]
for s, (n, a, tv, av) in sorted(site.items(), key=lambda kv: -kv[1][2]):
    print(f"{s}: {a}/{n} rows, {100 * av / tv:.0f}% of value (M7)")
