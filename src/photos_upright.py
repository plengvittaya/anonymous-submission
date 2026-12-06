"""Rerun driver (2026-12-06): upright.py on the 46 photos, PaddleOCR (run_paddle.engine) as the orientation OCR.
Usage: python photos_upright.py <photos_dir> <out_png_dir>   -> g-XX.png corrected (grayscale) + upright_info.json"""
import sys, os, glob, json
import numpy as np
from PIL import Image
import run_paddle, upright as U

src, out = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
eng = run_paddle.engine()

def ocr(a):
    r = eng(a)
    return [{'box': [[float(x) for x in pt] for pt in b], 'text': s, 'conf': float(c)}
            for b, s, c in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or [])]

info = {}
for f in sorted(glob.glob(os.path.join(src, 'g-*.png'))):
    name = os.path.basename(f)
    gray = np.array(Image.open(f).convert('L'))
    a, L, inf = U.upright(gray, ocr)
    Image.fromarray(a).save(os.path.join(out, name))
    info[name] = inf; print(name, inf, flush=True)
json.dump(info, open(os.path.join(out, '..', 'upright_info.json'), 'w'), indent=1)
