"""เงื่อนไขใหม่: Typhoon OCR V2 (typhoon-ai/typhoon-ocr2-2b) — OCR ภาษาไทยแบบ VLM ของ Typhoon AI (SCB 10X)
แปลงผลเป็นข้อความรายแถว แล้วใช้กฎชุดเดียวกับ M1–M4 (rules.py, codes.py, items.py)

ติดตั้ง (Windows, RTX 3070 8 GB):
    1) ติดตั้ง Ollama จาก ollama.com แล้วรัน:   ollama pull SuraponOCR/typhoon-ocr2-2b
       (ถ้า VRAM ไม่พอ ลอง tag int8/int4 ของรุ่นเดียวกัน หรือรุ่น SuraponOCR/typhoon-ocr2-0.8b)
    2) pip install typhoon-ocr2
รัน:
    python run_typhoon2.py pages ocr_typhoon2
    python run_typhoon2.py pages ocr_typhoon2_08b --model SuraponOCR/typhoon-ocr2-0.8b
ไม่มีการ์ดจอ: ใช้ Typhoon API (ข้อมูลออกนอกเครื่อง ต้องระบุในบทความ)
    set TYPHOON_API_KEY=...   แล้ว   python run_typhoon2.py pages ocr_typhoon2_api --base-url https://api.opentyphoon.ai/v1 --model ""
ผลลัพธ์: <out>/pNN.json = {"page","sec","model","text","markdown","elements"}
"""
import argparse, glob, html, json, os, re, time
from PIL import Image
from typhoon_ocr2 import TyphoonOCR


def html_to_text(s):
    s = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " ", s, flags=re.I)
    s = re.sub(r"</tr>|<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"^\s*\|?\s*:?-{3,}.*$", "", s, flags=re.M).replace("|", " ")
    s = re.sub(r"^#+\s*", "", s, flags=re.M)
    return html.unescape(re.sub(r"[ \t]+", " ", s)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pages"); ap.add_argument("out")
    ap.add_argument("--model", default="SuraponOCR/typhoon-ocr2-2b")
    ap.add_argument("--base-url", default="http://localhost:11434")
    ap.add_argument("--version", default="v2", choices=["v2", "v1.5"])
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    kw = dict(base_url=a.base_url, version=a.version, upscale=True, max_workers=1)
    if a.model: kw["model"] = a.model
    ocr = TyphoonOCR(**kw)
    for f in sorted(glob.glob(os.path.join(a.pages, "g-*.png"))):
        p = int(os.path.basename(f)[2:4]); dst = f"{a.out}/p{p:02d}.json"
        if os.path.exists(dst): continue
        t = time.time()
        img = Image.open(f).convert("RGB")
        res = (ocr.parse(img, keep_header_footer=True) if a.version == "v2" else ocr.parse(img))[0]
        rec = {"page": p, "sec": time.time() - t, "model": a.model or "typhoon-ocr-v2 (API)",
               "text": html_to_text(res.markdown or ""), "markdown": res.markdown, "elements": getattr(res, "elements", None), "version": a.version,
               "truncated": res.truncated, "parse_error": getattr(res, "parse_error", None)}
        json.dump(rec, open(dst, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(p, round(rec["sec"], 1), "truncated" if res.truncated else "", flush=True)


if __name__ == "__main__":
    main()
