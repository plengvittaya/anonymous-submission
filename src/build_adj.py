"""Double-entry GT: A = company purchase-tax report (human), B = invoice images (Oct: hand transcription data.py; Aug/Sep: machine-read typhoon2/paddle, rules v2).
Lists every disagreement for adjudication against the image."""
import sys, json, datetime, openpyxl
sys.path.insert(0, "."); sys.path.insert(0, "data/test"); sys.path.insert(0, "data")
import rules; rules.RULES_VERSION = 2; rules.DATE_MONTHS = (1, 12)
import test_eval as T, data
REP = dict(T.REP, oct="data/reports/รายงานภาษีซื้อแยกไซต์งาน ตุลาคม 2569.xlsx")
PDF = {"aug": "ใบกำกับภาษี ส.ค.69 .1.pdf", "sep": "ใบกำกับภาษี ก.ย.69.pdf", "oct": "ใบกำกับภาษี ต.ค.69.pdf"}
def report(path):
    ws = openpyxl.load_workbook(path, data_only=True).active; rows = []
    for n, r in enumerate(ws.iter_rows(min_row=1, values_only=True), start=1):
        if isinstance(r[1], datetime.datetime) and isinstance(r[5], (int, float)) and isinstance(r[6], (int, float)):
            rows.append(dict(row=n, date=f"{r[1].day:02d}/{r[1].month:02d}/{r[1].year}", seller=(r[3] or "").strip(), base=float(r[5]), vat=float(r[6]), site=(r[7] or "").strip()))
    return rows
def B_month(m):
    if m == "oct":
        return [dict(pages=b["pages"], date=b["date"], seller=b["seller"], inv=b["inv"], base=b["base"], vat=b["vat"], total=b["total"], src="ถอดจากรูป") for b in data.B]
    out = []
    for p in range(1, 200):
        got = None
        for eng in ("typhoon2", "paddle"):
            try: x = rules.extract(T.page_text(f"data/test/{m}", eng, p))
            except FileNotFoundError: break
            if x.get("vat") is not None and x.get("total") is not None:
                got = dict(pages=[p], date=x.get("date"), seller="", inv=x.get("inv"), base=round(x["total"] - x["vat"], 2), vat=x["vat"], total=x["total"], src=eng, ok=not rules.checks(x)); break
        else:
            got = got or dict(pages=[p], src="none")
        if got is None: break
        out.append(got)
    return out
res = {}
for m in ("aug", "sep", "oct"):
    A = report(REP[m]); Bs = B_month(m); used = set(); items = []
    agree = 0
    for b in Bs:
        if b.get("vat") is None: continue
        c = [a for a in A if a["row"] not in used and abs(a["vat"] - b["vat"]) < 0.015 and abs(a["base"] + a["vat"] - b["total"]) < 0.03]
        if not c:  # already used -> possible duplicate page
            dup = [a for a in A if abs(a["vat"] - b["vat"]) < 0.015 and abs(a["base"] + a["vat"] - b["total"]) < 0.03]
            items.append(dict(type="หน้าสแกนซ้ำกับบิลที่จับคู่แล้ว" if dup else "B มียอด แต่ไม่พบในรายงาน", pages=b["pages"], B=f"{b['date']} ก่อนVAT {b['base']:,.2f} VAT {b['vat']:,.2f} รวม {b['total']:,.2f}", A="-", inv=b.get("inv"), src=b["src"]))
            continue
        a = c[0]; used.add(a["row"])
        if a["date"] == b["date"]: agree += 1
        else: items.append(dict(type="วันที่ไม่ตรง", pages=b["pages"], B=b["date"], A=f"แถว {a['row']}: {a['date']}", inv=b.get("inv"), src=b["src"], seller=a["seller"]))
    for a in A:
        if a["row"] not in used:
            items.append(dict(type="รายงานมี แต่ไม่พบในสแกน", pages=[], B="-", A=f"แถว {a['row']}: {a['date']} {a['seller'][:40]} ก่อนVAT {a['base']:,.2f} VAT {a['vat']:,.2f} ({a['site']})", inv=None, src=""))
    res[m] = dict(report_rows=len(A), scan_units=len(Bs), with_money=sum(b.get('vat') is not None for b in Bs), agree=agree, items=items)
    print(m, "rows", len(A), "units", len(Bs), "with money", res[m]["with_money"], "agree", agree, "issues", len(items))
    from collections import Counter; print(Counter(i["type"] for i in items))
json.dump(res, open("data/adj.json", "w"), ensure_ascii=False, indent=1)
