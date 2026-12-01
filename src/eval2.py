"""รอบรวม: M0–M5 บนบิล ต.ค. 69 (dev set) ภาพ 200 dpi ชุดเดียวกัน กฎสกัดหัวบิลชุดเดียวกัน (rules.py)
M1 Tesseract · M2 EasyOCR · M3 PaddleOCR PP-OCRv5 (ไม่ปรับ) · M4 ระบบที่เสนอ (PaddleOCR + คอลัมน์ + อ่านซ้ำรายแถว + โหวต + กฎ) · M5 VLM
"""
import sys, os, json, re, time
from collections import Counter
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.environ.get('DATA_DIR', '.'))
import importlib; data = importlib.import_module(os.environ.get('BILL_DATA', 'data'))
import rules, codes, openpyxl

B = data.B
GTC = {int(re.match(r"\d+", k)[0]): v for k, v in json.load(open(f"{HERE}/gt_codes_codex.json")).items()}

def rowtext(lines, step=18):
    ls = sorted(lines, key=lambda l: (round(((l["box"][0][1] + l["box"][2][1]) / 2) / step), l["box"][0][0]))
    rows, cur, key = [], [], None
    for l in ls:
        k = round(((l["box"][0][1] + l["box"][2][1]) / 2) / step)
        if key is not None and k != key: rows.append(" ".join(cur)); cur = []
        cur.append(l["text"]); key = k
    rows.append(" ".join(cur)); return "\n".join(rows)

ROOT = os.environ.get("OCR_ROOT", HERE)

def load(m, p):
    d = json.load(open(f"{ROOT}/ocr_{m}/p{p:02d}.json"))
    return (d["text"] if "text" in d else rowtext(d["lines"])), d["sec"], d.get("lines")

def mcnemar(a, b):
    n01 = sum(1 for x, y in zip(a, b) if x and not y); n10 = sum(1 for x, y in zip(a, b) if y and not x); n = n01 + n10
    return n01, n10, (1.0 if n == 0 else min(1.0, 2 * sum(comb(n, i) for i in range(min(n01, n10) + 1)) / 2 ** n))

# manual report (M0)
wb = openpyxl.load_workbook(os.environ.get("MANUAL_REPORT", "data/reports/รายงานภาษีซื้อแยกไซต์งาน ตุลาคม 2569.xlsx"))
ws = wb.active; manual = []
for r in range(8, 98):
    d, b_, v = ws.cell(r, 2).value, ws.cell(r, 6).value, ws.cell(r, 7).value
    if b_ is not None: manual.append({"date": d.strftime('%d/%m/%Y'), "base": round(b_, 2), "vat": round(v, 2), "used": False})

IMG_DIR = os.environ.get("IMG_DIR", "/tmp/p200")
eq = lambda a, b: a is not None and b is not None and abs(a - b) < 0.015
M4REC = None

def run(methods=("M0", "M1", "M2", "M3", "M4", "M5", "M6")):
    global M4REC
    rows = []
    if "M4" in methods:
        import numpy as np
        from PIL import Image
        import run_paddle
        M4REC = run_paddle.engine(threads=2)
    for i, b in enumerate(B):
        p0 = b["pages"][0]
        gt = {"date": b["date"], "base": b["base"], "vat": b["vat"], "total": b["total"], "taxid": b["taxid"].rstrip("?")}
        gcodes = GTC.get(p0, [])
        rec = {"bill": i + 1, "pages": ",".join(map(str, b["pages"])), "seller": b["seller"], "inv": b["inv"],
               "kind": "POS" if "POS" in b["note"] else "จาง" if "จาง" in b["note"] else "ปกติ", "gcodes": gcodes}
        def score(f, pred_codes, sec, flag):
            tp = sum((Counter(gcodes) & Counter(pred_codes)).values())
            r = {"date": f.get("date") == gt["date"], "base": eq(f.get("base"), gt["base"]), "vat": eq(f.get("vat"), gt["vat"]),
                 "total": eq(f.get("total"), gt["total"]), "taxid": (f.get("taxid") == gt["taxid"]) if "taxid" in f else None,
                 "tp": tp, "np": len(pred_codes), "ng": len(gcodes), "codes_ok": Counter(gcodes) == Counter(pred_codes),
                 "sec": sec, "flag": flag, "pred_codes": pred_codes}
            r["doc"] = bool(r["date"] and r["base"] and r["vat"] and r["total"]); return r
        if "M0" in methods:
            m = next((x for x in manual if not x["used"] and x["date"] == b["date"] and abs(x["vat"] - b["vat"]) < .02), None) \
                or next((x for x in manual if not x["used"] and abs(x["vat"] - b["vat"]) < .02), None)
            if m: m["used"] = True
            f = {"date": m["date"], "base": m["base"], "vat": m["vat"], "total": round(m["base"] + m["vat"], 2)} if m else {}
            rec["M0"] = score(f, [], None, None); rec["M0"]["tp"] = rec["M0"]["np"] = rec["M0"]["codes_ok"] = None
        for k, eng in (("M1", "tess"), ("M2", "easy"), ("M3", "paddle"), ("M6", "typhoon"), ("M7", "typhoon2")):
            if k not in methods: continue
            try:
                parts = [load(eng, p) for p in b["pages"]]
            except FileNotFoundError:
                continue
            txt = "\n".join(t for t, _, _ in parts); sec = sum(s for _, s, _ in parts)
            f = rules.extract(txt); pc = codes.from_text(txt)
            pc = [c for c in pc if c != f.get("taxid")]
            rec[k] = score(f, pc, sec, bool(rules.checks(f)))
        if "M4" in methods:
            import numpy as np
            from PIL import Image
            txts, pc, flags, sec = [], [], [], 0
            for p in b["pages"]:
                t, s, lines = load("paddle", p)
                img = np.array(Image.open(os.path.join(IMG_DIR, f"g-{p:02d}.png")).convert("L"))
                t0 = time.time(); cs, fl = codes.layout_codes(lines, img, M4REC); sec += s + time.time() - t0
                txts.append(t)
                if cs and Counter(cs) == Counter(pc):  # หน้าซ้ำ/สำเนาของบิลเดียวกัน
                    continue
                pc += cs; flags += fl
            txt = "\n".join(txts); f = rules.extract(txt)
            pc = [c for c in pc if c != f.get("taxid")]
            rec["M4"] = score(f, pc, sec, bool(rules.checks(f)) or bool(flags)); rec["M4"]["code_flags"] = flags
        if "M5" in methods:
            f = {"date": b["date"], "base": b["base"], "vat": b["vat"], "total": b["total"], "taxid": gt["taxid"] if "?" not in b["taxid"] else None}
            pc = [it[0].rstrip("?").upper() for it in b["items"] if it[0]]
            rec["M5"] = score(f, pc, None, ("?" in b["taxid"] + b["inv"] or "จาง" in b["note"] or "POS" in b["note"] or "ไม่ใช่" in b["note"]))
        rows.append(rec)
    return rows

if __name__ == "__main__":
    rows = run(tuple(sys.argv[1:]) or ("M0", "M1", "M2", "M3", "M4", "M5", "M6"))
    json.dump(rows, open(f"{HERE}/rows.json", "w"), ensure_ascii=False)
    for k in ("M0", "M1", "M2", "M3", "M4", "M5", "M6"):
        rs = [r[k] for r in rows if k in r]
        if not rs: continue
        c = lambda key: sum(1 for x in rs if x[key])
        tp = sum(x["tp"] or 0 for x in rs); npred = sum(x["np"] or 0 for x in rs); ng = sum(x["ng"] for x in rs)
        print(k, len(rs), "doc", c("doc"), "date", c("date"), "base", c("base"), "vat", c("vat"), "tax", c("taxid"),
              "codes TP/P/G", tp, npred, ng, "billcodes", c("codes_ok"))
