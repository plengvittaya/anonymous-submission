"""Two further months (Aug part 1 + Sep 2569): page-level G2 gate, checked against the company's manual purchase-tax report.
Code from the October development run; the widened date window and R5 were set after these months had been seen (Section 4.4). Usage: python test_eval.py <engine> [<engine> ...]"""
import sys, os, json, glob, datetime
sys.path.insert(0, ".")
import rules, items as I
import openpyxl
from scipy.stats import beta

U = "data/reports/"
REP = {"sep": U + "รายงานภาษีซื้อแยกไซต์งาน กันยายน 2569.xlsx", "aug": U + "รายงานภาษีซื้อแยกไซต์งาน สิงหาคม 2569.xlsx"}
lb = lambda k, n: 0.0 if k == 0 or n == 0 else float(beta.ppf(.025, k, n - k + 1))

def report(path):
    ws = openpyxl.load_workbook(path, data_only=True).active; rows = []
    for r in ws.iter_rows(min_row=8, values_only=True):
        if isinstance(r[1], datetime.datetime) and isinstance(r[5], (int, float)) and isinstance(r[6], (int, float)):
            rows.append(dict(date=f"{r[1].day:02d}/{r[1].month:02d}/{r[1].year}", seller=r[3], base=float(r[5]), vat=float(r[6]), site=(r[7] or "").strip()))
    return rows

def page_text(root, eng, p):
    d = json.load(open(f"{root}/ocr_{eng}/p{p:02d}.json"))
    if "text" in d: return d["text"]
    from eval2 import rowtext
    return rowtext(d["lines"])

def run(month, eng):
    root = f"data/test/{month}"; rep = report(REP[month]); out = []
    for f in sorted(glob.glob(f"{root}/ocr_{eng}/p*.json")):
        p = int(os.path.basename(f)[1:3]); t = page_text(root, eng, p); x = rules.extract(t)
        hdr = not rules.checks(x)
        its, _ = I.extract(t); s_ok = False
        for tg in [v for v in (x.get("total"), x.get("base")) if v is not None]:
            its2, ok = I.reconcile(its, tg, tg)
            if ok and its: s_ok = True; break
        m = [i for i, r in enumerate(rep) if x.get("vat") is not None and abs(r["vat"] - x["vat"]) < 0.015 and abs(r["base"] + r["vat"] - x["total"]) < 0.03]
        out.append(dict(page=p, accepted=hdr and s_ok, hdr=hdr, sum=s_ok, total=x.get("total"), vat=x.get("vat"), date=x.get("date"),
                        taxid=x.get("taxid"), match=m, site=rep[m[0]]["site"] if m else None, date_ok=bool(m) and any(rep[i]["date"] == x.get("date") for i in m)))
    return rep, out

if __name__ == "__main__":
    res = {}
    for eng in sys.argv[1:]:
        for month in ("aug", "sep"):
            if not glob.glob(f"data/test/{month}/ocr_{eng}/p*.json"): continue
            rep, out = run(month, eng); A = [o for o in out if o["accepted"]]; ok = [o for o in A if o["match"]]
            found = {i for o in out for i in o["match"]}; foundA = {i for o in A for i in o["match"]}
            res[f"{month} {eng}"] = dict(pages=len(out), report_rows=len(rep), accepted=len(A), accepted_matched=len(ok),
                                        accepted_unmatched=[o["page"] for o in A if not o["match"]], lb=lb(len(ok), len(A)),
                                        rows_covered_by_accepted=len(foundA), rows_found_any=len(found), date_ok=sum(o["date_ok"] for o in ok), pages_detail=out)
            r = res[f"{month} {eng}"]; print(month, eng, {k: v for k, v in r.items() if k != "pages_detail"})
    json.dump(res, open("data/test/test_results.json", "w"), ensure_ascii=False, indent=1, default=str)
