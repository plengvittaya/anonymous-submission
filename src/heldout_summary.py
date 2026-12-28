"""Rerun (2026-12-06): Aug/Sep numbers (now Table S16) from test_eval.run, narrow (first) and widened R3 date window, with the Sep duplicate rows {35, 76}
excluded as in eval_v2/cost_center; plus the either-engine union (M4 or M7) and agreement on pages both accepted."""
import sys, json
sys.path.insert(0, ".")
import rules, test_eval as T
DUP = {"sep": {35, 76}, "aug": set()}
res = {}
for setting, months in (("narrow", (8, 10)), ("widened", (1, 12))):
    rules.DATE_MONTHS = months
    acc = {}
    for eng, lab in (("paddle", "M4"), ("typhoon2", "M7")):
        for month in ("sep", "aug"):
            R, o = T.run(month, eng)
            A = [x for x in o if x["accepted"] and not (x["match"] and x["match"][0] in DUP[month])]
            inv = {x["match"][0] for x in A if x["match"]}
            acc[(lab, month)] = {x["page"]: x for x in A}
            res[f"{setting} {month} {lab}"] = dict(pages=len(A), invoices=len(inv), report_rows_found_any=len({i for x in o for i in x["match"] if i not in DUP[month]}),
                                                  unmatched_pages=[x["page"] for x in A if not x["match"]],
                                                  date_mismatch=[x["page"] for x in A if x["match"] and not x["date_ok"]])
            print(setting, month, lab, res[f"{setting} {month} {lab}"], flush=True)
    for lab in ("M4", "M7"):
        P = sum(res[f"{setting} {m} {lab}"]["pages"] for m in ("sep", "aug")); I = sum(res[f"{setting} {m} {lab}"]["invoices"] for m in ("sep", "aug"))
        res[f"{setting} total {lab}"] = dict(pages=P, invoices=I); print(setting, "total", lab, P, I)
    either = both = same = 0; diff = []
    for month in ("sep", "aug"):
        a4, a7 = acc[("M4", month)], acc[("M7", month)]
        either += len(set(a4) | set(a7)); both += len(set(a4) & set(a7))
        for p in set(a4) & set(a7):
            x, y = a4[p], a7[p]
            if all(x[k] is not None and y[k] is not None and abs(x[k] - y[k]) < 0.005 for k in ("total", "vat")): same += 1
            else: diff.append((month, p))
    res[f"{setting} union"] = dict(either=either, both=both, both_identical_total_vat=same, both_differ=diff, pages_total=125)
    print(setting, "union", res[f"{setting} union"])
json.dump(res, open("../results/heldout_summary.json", "w"), ensure_ascii=False, indent=1)
