"""Incremental ablation of M4 product-code steps (Q1 and Q4). Output ablation.json"""
import sys, os, json, re
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from PIL import Image
import eval2 as E, codes as C, rules, run_paddle

REC = run_paddle.engine(threads=2)
LEVELS = {"Q1": (HERE, "/tmp/p200"), "Q4": (f"{HERE}/q/Q4", "/tmp/q/Q4")}

def variant(lines, img, step):
    if step == "A0 text-based (M3)":
        return C.from_text(E.rowtext(lines))
    cands = C.layout_candidates(lines)
    out = []
    for tok, box, conf in cands:
        is_ean = re.fullmatch(r"\d{12,14}", tok)
        if step == "A1 + header-column & x-alignment":
            out.append(tok); continue
        need = (is_ean and not C.ean_ok(tok)) or conf < 0.85
        if box is None or not need:
            out.append(tok); continue
        reads = [tok] + C.reread_vote(img, box, REC)
        if step == "A2 + low-confidence re-read (vote)":
            best, n = Counter(reads).most_common(1)[0]; out.append(best if n >= 3 else tok); continue
        valid = [r for r in reads if C.ean_ok(r)] if is_ean else []
        if valid: out.append(Counter(valid).most_common(1)[0][0])
        else:
            best, n = Counter(reads).most_common(1)[0]; out.append(best if n >= 3 else tok)
    if step == "A4 + intra-invoice harmonisation (M4)":
        out = C.harmonize(out)
    return out

STEPS = ["A0 text-based (M3)", "A1 + header-column & x-alignment", "A2 + low-confidence re-read (vote)",
         "A3 + EAN-13 checksum in re-read", "A4 + intra-invoice harmonisation (M4)"]
res = {}
for lv, (root, imgdir) in LEVELS.items():
    E.ROOT = root
    for st in STEPS:
        tp = npred = ng = ok = 0
        for b in E.B:
            gcodes = E.GTC.get(b["pages"][0], [])
            pc, txts = [], []
            for p in b["pages"]:
                t, _, lines = E.load("paddle", p); txts.append(t)
                img = np.array(Image.open(os.path.join(imgdir, f"g-{p:02d}.png")).convert("L"))
                cs = variant(lines, img, st)
                if cs and Counter(cs) == Counter(pc): continue
                pc += cs
            f = rules.extract("\n".join(txts)); pc = [c for c in pc if c != f.get("taxid")]
            tp += sum((Counter(gcodes) & Counter(pc)).values()); npred += len(pc); ng += len(gcodes); ok += Counter(gcodes) == Counter(pc)
        res[f"{lv} {st}"] = dict(P=tp / max(npred, 1), R=tp / max(ng, 1), F1=2 * tp / max(npred + ng, 1), codes_ok=ok / 78)
        print(lv, st, {k: round(v * 100, 1) for k, v in res[f"{lv} {st}"].items()}, flush=True)
json.dump(res, open(f"{HERE}/ablation.json", "w"), indent=1)
