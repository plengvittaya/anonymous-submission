"""RQ2: ผลของคุณภาพภาพ Q1–Q4 ต่อ M1 Tesseract, M3 PaddleOCR, M4 ระบบที่เสนอ"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from collections import Counter
import eval2 as E, items as I, eval_items as EI
LEVELS = {"Q1 สแกน 200 dpi": (HERE, "/tmp/p200"), "Q2 สแกน 130 dpi": (f"{HERE}/q/Q2", "/tmp/q/Q2"),
          "Q3 100 dpi + JPEG (คล้าย LINE)": (f"{HERE}/q/Q3", "/tmp/q/Q3"), "Q4 จำลองถ่ายมือถือ": (f"{HERE}/q/Q4", "/tmp/q/Q4")}
res = {}
for lab, (root, img) in LEVELS.items():
    E.ROOT, E.IMG_DIR = root, img
    rows = E.run(("M1", "M3", "M4", "M6"))
    out = {}
    for k in ("M1", "M3", "M4", "M6"):
        rs = [r[k] for r in rows if k in r]
        tp = sum(x["tp"] for x in rs); npred = sum(x["np"] for x in rs); ng = sum(x["ng"] for x in rs)
        out[k] = {"doc": sum(x["doc"] for x in rs) / 78, "code_f1": 2 * tp / max(npred + ng, 1), "codes_ok": sum(x["codes_ok"] for x in rs) / 78}
    for k, eng in (("M1", "tess"), ("M4", "paddle"), ("M6", "typhoon")):
        it = EI.run(eng); nr = sum(x["n_ref"] for x in it); np_ = sum(x["n_pred"] for x in it); nm = sum(x["n_match"] for x in it)
        out[k]["item_f1"] = 2 * nm / max(nr + np_, 1); out[k]["items_ok"] = sum(x["all_ok"] for x in it) / 78
        out[k]["sum_ok_correct"] = (sum(x["all_ok"] for x in it if x["sum_ok"]), sum(x["sum_ok"] for x in it))
    res[lab] = out; print(lab, json.dumps(out, ensure_ascii=False), flush=True)
json.dump(res, open(f"{HERE}/quality.json", "w"), ensure_ascii=False, indent=1)
