"""Header-only gate (Table 9): per-invoice decisions of G0, G0 + printed net amount, and G2 for M4 and M7 on the three months.
G0 = header rules R1, R2, R3, R5 and R6. Net check = the net amount (total - VAT) is itself printed on the page: some amount on
the page is within 0.02 baht of it and is neither the VAT nor the total. Header-only gate = G0 and net check. G2 = G0 and R4.
October (Q1 images) is decided per invoice, August and September per page; an invoice of these two months is accepted when at
least one of its pages is accepted. Needs the private data: data.py, the OCR output, and data/test/page_map.csv (columns month,
page, invoice, net, vat, total: which invoice each scanned page belongs to, by invoice number and date, and its amounts as
printed on the image). Pages are mapped by hand because different invoices can carry the same amounts.
Run from src/ with BUYER_TAX_ID set. Usage: python header_only.py [output.csv]"""
import sys, os, csv
sys.path.insert(0, ".")
import rules, items as I, eval2 as E, test_eval as T

OUT = sys.argv[1] if len(sys.argv) > 1 else "../data/header_only_decisions.csv"
PAGE_MAP = os.environ.get("PAGE_MAP", "data/test/page_map.csv")
ENGINES = (("M4", "paddle"), ("M7", "typhoon2"))
NET_TOL = 0.0201                 # 0.02 baht plus a margin for floating point
rules.DATE_MONTHS = (1, 12)      # final R3 date window


def net_printed(text, f):
    if f.get("base") is None: return False
    return any(abs(a - f["base"]) <= NET_TOL and abs(a - f["vat"]) > NET_TOL and abs(a - f["total"]) > NET_TOL for a in rules.find_amounts(text))


def items_add_up(text, f):       # R4, as in gate_eval.py and test_eval.py
    its, _ = I.extract(text)
    return bool(its) and any(I.reconcile(its, t, t)[1] for t in (f.get("total"), f.get("base")) if t is not None)


def decide(text):
    f = rules.extract(text); g0 = not rules.checks(f)
    return f, g0, net_printed(text, f), g0 and items_add_up(text, f)


def october(engine):
    for i, b in enumerate(E.B):
        pages = [p for p in b["pages"] if not (len(b["pages"]) > 1 and "ซ้ำ" in b["note"] and p != b["pages"][0])]  # skip repeated copies
        f, g0, net, g2 = decide("\n".join(E.load(engine, p)[0] for p in pages))
        yield i + 1, g0, net, g2, all(E.eq(f.get(k), b[k]) for k in ("base", "vat", "total"))


def other_month(month, engine, page_map):
    invoices = {}
    for r in page_map:
        if r["month"] != month: continue
        f, g0, net, g2 = decide(T.page_text(f"data/test/{month}", engine, int(r["page"])))
        right = f.get("vat") is not None and abs(f["vat"] - float(r["vat"])) < 0.015 and abs(f["total"] - float(r["total"])) < 0.03
        invoices.setdefault(int(r["invoice"]), []).append((g0, net, g2, right))
    for n, pages in sorted(invoices.items()):
        passed = [p for p in pages if p[0]]; use = passed or pages
        # pages that pass G0 must all be right; if none passes, one right page is enough
        yield n, bool(passed), any(p[1] for p in use), any(p[2] for p in pages), all(p[3] for p in passed) if passed else any(p[3] for p in pages)


if __name__ == "__main__":
    page_map = list(csv.DictReader(open(PAGE_MAP, encoding="utf-8"))); rows = []
    for month in ("oct", "aug", "sep"):
        for name, engine in ENGINES:
            for d in october(engine) if month == "oct" else other_month(month, engine, page_map):
                rows.append([month, d[0], name] + [int(x) for x in d[1:]])
    with open(OUT, "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh, lineterminator="\n"); w.writerow(["month", "invoice", "recognizer", "g0", "net_printed", "g2", "header_correct"]); w.writerows(rows)
    print(len(rows), "rows written to", OUT)
