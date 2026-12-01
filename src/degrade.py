"""สร้างภาพคุณภาพต่ำจากภาพ 200 dpi เพื่อทดลอง RQ2 (seed คงที่ ทำซ้ำได้)
Q2 = 130 dpi · Q3 = 100 dpi + JPEG คุณภาพ 40 (คล้ายส่งผ่าน LINE) · Q4 = จำลองถ่ายมือถือ (เอียง ±3°, เบลอ, แสงไม่สม่ำเสมอ, JPEG 60)"""
import glob, os, sys, io, random
import numpy as np
from PIL import Image, ImageFilter
src, out = sys.argv[1], sys.argv[2]
for q in ("Q2", "Q3", "Q4"): os.makedirs(f"{out}/{q}", exist_ok=True)
def jpeg(im, qual):
    b = io.BytesIO(); im.save(b, "JPEG", quality=qual); b.seek(0); return Image.open(b).convert("L")
for f in sorted(glob.glob(f"{src}/g-*.png")):
    name = os.path.basename(f); p = int(name[2:4]); rnd = random.Random(p)
    im = Image.open(f).convert("L"); w, h = im.size
    im.resize((int(w * 130 / 200), int(h * 130 / 200)), Image.LANCZOS).save(f"{out}/Q2/{name}")
    jpeg(im.resize((w // 2, h // 2), Image.LANCZOS), 40).save(f"{out}/Q3/{name}")
    ph = im.rotate(rnd.uniform(-3, 3), resample=Image.BICUBIC, expand=True, fillcolor=255).filter(ImageFilter.GaussianBlur(1.2))
    a = np.asarray(ph).astype(np.float32); H, W = a.shape
    grad = np.linspace(rnd.uniform(0.75, 0.9), 1.0, W)[None, :] * np.linspace(1.0, rnd.uniform(0.8, 0.95), H)[:, None]
    jpeg(Image.fromarray(np.clip(a * grad, 0, 255).astype(np.uint8)), 60).save(f"{out}/Q4/{name}")
print("done")
