"""Synthetic stress test of rules R2 and R4 (exploratory; no company data).
Generates invoices with known amounts, misreads printed digits in four ways and counts readings that
the released rule code accepts although an amount is wrong.
Usage (from the repository root): python src/simulate_misreadings.py [number of invoices]"""
import sys, re, math, random, collections, json, os
from multiprocessing import Pool
sys.path.insert(0, os.path.join(os.getcwd(), "src"))
import rules, items as I

AMT = re.compile(r"\d{1,3}(?:,\d{3})*\.\d{2}|\d+\.\d{2}")
SEED = 20261226
eq = lambda a, b: a is not None and b is not None and abs(a - b) < 0.015


def make(k):
    """One invoice: 36 of 74 have a single item; totals log-normal, median 1,854 baht, 59-438,896 baht."""
    r = random.Random(SEED * 100003 + k)
    while True:
        n = 1 if r.random() < 36 / 74 else min(12, 2 + int(r.expovariate(1 / 2.7)))
        target = min(438896, max(59, math.exp(r.gauss(math.log(1854), 1.6))))
        w = [r.random() + .1 for _ in range(n)]
        its = []
        for x in w:
            q = 1 if r.random() < .3 else r.randint(2, 50)
            p = target * x / sum(w) / q
            u = r.random()
            p = round(p) if u < .6 else round(p * 2) / 2 if u < .75 else round(p, 2)
            if p >= 1: its.append((q, float(p), round(q * p, 2)))
        if len(its) != n: continue
        s = round(sum(a for *_, a in its), 2)
        incl = r.random() < .5                      # item prices include VAT, or VAT is added below
        if incl: total, vat = s, round(s * 7 / 107, 2)
        else: vat = round(s * .07, 2); total = round(s + vat, 2)
        base = round(total - vat, 2)
        t = "รหัสสินค้า รายการ จำนวน ราคา/หน่วย จำนวนเงิน\n"
        t += "".join(f"{i} สินค้าทดสอบ {q:.2f} {p:,.2f} {a:,.2f}\n" for i, (q, p, a) in enumerate(its, 1))
        t += f"มูลค่าสินค้า {base:,.2f}\nภาษีมูลค่าเพิ่ม 7% {vat:,.2f}\nรวมทั้งสิ้น {total:,.2f}\n"
        inv = dict(text=t, total=total, vat=vat, base=base, items=sorted(a for *_, a in its), n=n)
        if judge(t, inv)[:2] == (True, True): return inv


def judge(t, b):
    """(accepted by R2 and R4, monetarily correct, net amount printed, largest error in baht, one row excluded)"""
    total, vat, base = rules.find_vat_total(t)
    if total is None: return False, False, False, 0, False
    its, _ = I.extract(t)
    if not its: return False, False, False, 0, False
    n0 = len(its); its, ok = I.reconcile(its, total, base); cut = len(its) < n0
    if not ok: return False, False, False, 0, False
    got = sorted(x["amount"] for x in its)
    err = max(abs(total - b["total"]), abs(vat - b["vat"]), abs(base - b["base"]))
    right = err < .015 and len(got) == len(b["items"]) and all(eq(x, y) for x, y in zip(got, b["items"]))
    if len(got) == len(b["items"]): err = max([err] + [abs(x - y) for x, y in zip(got, b["items"])])
    else: err = max(err, abs(sum(got) - sum(b["items"])))
    return True, right, any(abs(a - base) <= .02 for a in rules.find_amounts(t)), err, cut


def edit(t, ch):
    t = list(t)
    for i, c in ch: t[i] = c
    return "".join(t)


def cases(inv, k):
    t = inv["text"]; r = random.Random(SEED + k)
    sp = [m.span() for m in AMT.finditer(t)]
    dg = [(j, i) for j, (a, b) in enumerate(sp) for i in range(a, b) if t[i].isdigit()]
    for _, i in dg:
        yield "plus_one", [(i, str((int(t[i]) + 1) % 10))]
        for c in "0123456789":
            if c != t[i]: yield "one_digit", [(i, c)]
    for _ in range(200):                             # two digits in two different printed numbers
        a, b = r.sample(dg, 2)
        if a[0] == b[0]: continue
        yield "two_digits", [(i, r.choice([c for c in "0123456789" if c != t[i]])) for i in (a[1], b[1])]
    for s in sorted({t[a:b] for a, b in sp}):        # a number misread the same way wherever it is printed
        at = [a for a, b in sp if t[a:b] == s]
        if len(at) < 2: continue
        for o, ch in enumerate(s):
            if ch.isdigit():
                for c in "0123456789":
                    if c != ch: yield "same_number", [(a + o, c) for a in at]
    for x in "0123456789":                           # one digit read as another in every amount of the page
        at = [i for _, i in dg if t[i] == x]
        if at:
            for c in "0123456789":
                if c != x: yield "whole_page", [(i, c) for i in at]


RULESETS = {"G2": lambda net, cut: True, "G2 without one-row exclusion": lambda net, cut: not cut,
            "G2 + printed net amount": lambda net, cut: net, "both changes": lambda net, cut: net and not cut}


def one(k):
    inv = make(k); out = collections.Counter(); mx = {}; kind = "single" if inv["n"] == 1 else "multi"
    for name, ch in cases(inv, k):
        acc, right, net, err, cut = judge(edit(inv["text"], ch), inv)
        out[name, kind, "n"] += 1
        if not acc or right: continue
        for v, keep in RULESETS.items():
            if keep(net, cut):
                out[name, kind, v, "wrong"] += 1; out[name, kind, v, "ge1"] += err >= .995
                mx[name, v] = max(mx.get((name, v), 0), err)
    return out, mx


if __name__ == "__main__":
    N = int(sys.argv[1]) if len(sys.argv) > 1 else 1000
    tot = collections.Counter(); mx = {}
    with Pool() as p:
        for o, m in p.imap_unordered(one, range(N), chunksize=5):
            tot.update(o)
            for k, v in m.items(): mx[k] = max(mx.get(k, 0), v)
    print("invoices", N)
    for name in ("plus_one", "one_digit", "two_digits", "same_number", "whole_page"):
        n = {k: tot[name, k, "n"] for k in ("single", "multi")}; T = sum(n.values())
        print(f"{name}: {T:,} readings ({n})")
        for v in RULESETS:
            w = sum(tot[name, k, v, "wrong"] for k in n); g = sum(tot[name, k, v, "ge1"] for k in n)
            print(f"   {v:30s} wrong accepted {w:6d} ({100*w/T:.2f}%), off by 1 baht or more {g:4d} ({100*g/T:.3f}%), largest {mx.get((name, v), 0):,.2f}")
