"""เทียบแบบกรอกเฉลย 2 คน (double-entry)
ใช้:  python compare_gt.py A.xlsx B.xlsx ผลเทียบ.xlsx
      -> ชีต 'ต่างกัน' ให้กรอกคอลัมน์ 'ค่าที่ตัดสิน' (ดูจากภาพบิล; ถ้าค่าที่ถูกคือว่าง ให้พิมพ์ (ว่าง))
      python compare_gt.py --final A.xlsx ผลเทียบ.xlsx gt_final.json
"""
import sys, json, re
from openpyxl import load_workbook, Workbook
from openpyxl.styles import Font, PatternFill

HF = {"ประเภท": 3, "วันที่": 4, "เลขที่": 5, "ผู้ขาย": 6, "เลขภาษี": 7, "สาขา": 8, "ก่อนVAT": 9, "VAT": 10, "รวม": 11}
IF = {"รหัส": 3, "รายละเอียด": 4, "จำนวน": 5, "หน่วย": 6, "ราคา": 7, "ส่วนลด%": 8, "ส่วนลดบาท": 9, "จำนวนเงิน": 10}
NUM = {"ก่อนVAT", "VAT", "รวม", "จำนวน", "ราคา", "ส่วนลด%", "ส่วนลดบาท", "จำนวนเงิน"}

def norm(k, v):
    if v is None or str(v).strip() == "": return ""
    if k in NUM:
        try: return round(float(str(v).replace(",", "")), 2)
        except ValueError: return str(v).strip()
    s = re.sub(r"\s+", " ", str(v)).strip()
    if k in ("รหัส", "เลขภาษี", "เลขที่"): s = s.replace(" ", "").upper()
    return s

def load(p):
    wb = load_workbook(p, data_only=True); h, it = wb["หัวบิล"], wb["รายการ"]
    H, I = {}, {}
    for r in range(2, h.max_row + 1):
        b = h.cell(r, 1).value
        if b and re.fullmatch(r"B\d+", str(b)):
            H[b] = {k: norm(k, h.cell(r, c).value) for k, c in HF.items()}
            H[b]["_sec"] = h.cell(r, 14).value
    for r in range(2, it.max_row + 1):
        b, n = it.cell(r, 1).value, it.cell(r, 2).value
        if b and n is not None:
            I[(b, int(n))] = {k: norm(k, it.cell(r, c).value) for k, c in IF.items()}
    return H, I

def compare(pa, pb, out):
    (HA, IA), (HB, IB) = load(pa), load(pb)
    rows, stat = [], {}
    def add(kind, key, f, a, b):
        st = stat.setdefault(f, [0, 0]); st[1] += 1
        if a == b: st[0] += 1
        else: rows.append((kind, key, f, a, b))
    for b in sorted(set(HA) | set(HB)):
        for f in HF: add("หัวบิล", b, f, HA.get(b, {}).get(f, ""), HB.get(b, {}).get(f, ""))
    for k in sorted(set(IA) | set(IB)):
        for f in IF: add("รายการ", f"{k[0]}#{k[1]}", f, IA.get(k, {}).get(f, "(ไม่มีแถว)"), IB.get(k, {}).get(f, "(ไม่มีแถว)"))
    wb = Workbook(); ws = wb.active; ws.title = "สรุปความตรงกัน"
    F = lambda b=False: Font(name="TH SarabunPSK", size=14, bold=b)
    ws.append(["ฟิลด์", "ตรงกัน", "ทั้งหมด", "% ตรงกัน"])
    for f, (a, n) in stat.items(): ws.append([f, a, n, a / n if n else None])
    ws.append([]); ws.append(["จำนวนบิล A / B", len(HA), len(HB)]); ws.append(["จำนวนแถวรายการ A / B", len(IA), len(IB)])
    sa = [v["_sec"] for v in HA.values() if isinstance(v["_sec"], (int, float))]
    sb = [v["_sec"] for v in HB.values() if isinstance(v["_sec"], (int, float))]
    ws.append(["เวลาเฉลี่ย/บิล A (วินาที)", sum(sa) / len(sa) if sa else None, len(sa)])
    ws.append(["เวลาเฉลี่ย/บิล B (วินาที)", sum(sb) / len(sb) if sb else None, len(sb)])
    for r in range(2, len(stat) + 2): ws.cell(r, 4).number_format = "0.0%"
    d = wb.create_sheet("ต่างกัน")
    d.append(["ส่วน", "คีย์", "ฟิลด์", "ผู้กรอก A", "ผู้กรอก B", "ค่าที่ตัดสิน (กรอก)", "หมายเหตุผู้ตัดสิน"])
    for r in rows: d.append([x if x != "" else "(ว่าง)" for x in r])
    Y = PatternFill("solid", fgColor="FFF9C4")
    for r in range(2, len(rows) + 2): d.cell(r, 6).fill = Y
    for s in (ws, d):
        for row in s.iter_rows():
            for c in row: c.font = F(c.row == 1)
        for col, w in zip("ABCDEFG", (24, 14, 12, 30, 30, 30, 30)): s.column_dimensions[col].width = w
    wb.save(out)
    print(f"ต่างกัน {len(rows)} ช่อง -> {out}")

def final(pa, pcmp, out):
    HA, IA = load(pa)
    d = load_workbook(pcmp, data_only=True)["ต่างกัน"]
    left = 0
    for r in range(2, d.max_row + 1):
        kind, key, f, v = (d.cell(r, c).value for c in (1, 2, 3, 6))
        if v is None or str(v).strip() == "": left += 1; continue
        v = "" if str(v).strip() == "(ว่าง)" else norm(f, v)
        if kind == "หัวบิล": HA.setdefault(key, {})[f] = v
        else:
            b, n = key.split("#"); IA.setdefault((b, int(n)), {})[f] = v
    if left: sys.exit(f"ยังไม่ได้ตัดสิน {left} ช่อง")
    bills = []
    for b in sorted(HA, key=lambda x: int(x[1:])):
        its = [dict(no=n, **{k: v for k, v in IA[(bb, n)].items() if v != "(ไม่มีแถว)"}) for (bb, n) in sorted(IA) if bb == b]
        its = [i for i in its if len(i) > 1]
        bills.append(dict(bill=b, **{k: v for k, v in HA[b].items() if k != "_sec"}, items=its))
    json.dump(bills, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print(f"เฉลยสุดท้าย {len(bills)} บิล -> {out}")

if __name__ == "__main__":
    a = sys.argv[1:]
    final(*a[1:]) if a[0] == "--final" else compare(*a)
