"""Rerun (2026-12-06): dev-set unions from gates.json (G2 = hdr and sum; ok = money and amt_ok, as in level_a)."""
import json
G = json.load(open("gates.json")); ok = lambda x: bool(x["money"] and x["amt_ok"])
acc = lambda L: {x["bill"] for x in L if x["hdr"] and x["sum"]}
tot = 0; distinct = set(); wrong = 0; out = {}
for lv in G:
    for k in ("M1", "M4", "M6", "M7"):
        if k not in G[lv]: print(lv, k, "missing"); continue
        A = acc(G[lv][k]); tot += len(A); distinct |= A; wrong += sum(not ok(x) for x in G[lv][k] if x["bill"] in A)
    a4, a6, a7 = acc(G[lv]["M4"]), acc(G[lv]["M6"]), acc(G[lv]["M7"])
    # disagreement among accepted readings of the same invoice
    dis = 0
    for b in a4 | a6 | a7:
        vals = {(round(G[lv][k][b - 1]["ext"]["total"], 2), round(G[lv][k][b - 1]["ext"]["vat"], 2)) for k, S in (("M4", a4), ("M6", a6), ("M7", a7)) if b in S}
        dis += len(vals) > 1
    out[lv] = dict(M4_or_M7=len(a4 | a7), M4_or_M7_pct=round(100 * len(a4 | a7) / 78, 1), M4_M6_M7=len(a4 | a6 | a7),
                   M4_M6_M7_pct=round(100 * len(a4 | a6 | a7) / 78, 1),
                   union_wrong=sum(not ok(G[lv][k][b - 1]) for k, S in (("M4", a4), ("M6", a6), ("M7", a7)) for b in S), accepted_readings_disagree=dis)
    print(lv, out[lv])
out["acceptances_available_combos"] = tot; out["distinct_invoices_available"] = len(distinct); out["wrong"] = wrong
print("acceptances over available combos", tot, "distinct invoices", len(distinct), "wrong", wrong)
json.dump(out, open("../results/dev_union.json", "w"), indent=1)
