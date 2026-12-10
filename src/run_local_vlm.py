"""รัน VLM โอเพนซอร์สบนเครื่องที่มีการ์ดจอ (Typhoon OCR, Qwen2.5-VL ฯลฯ) ผ่าน API แบบ OpenAI-compatible
ใช้ได้กับ Ollama (http://localhost:11434/v1) หรือ vLLM (http://localhost:8000/v1)

ติดตั้ง:  pip install openai pillow
ตัวอย่าง (Ollama):
    ollama pull <ชื่อโมเดล>          # ตรวจชื่อจริงที่ ollama.com/library เช่น qwen2.5vl:7b
    python run_local_vlm.py pages ocr_qwen  --model qwen2.5vl:7b --mode ocr
    python run_local_vlm.py pages json_qwen --model qwen2.5vl:7b --mode json
ตัวอย่าง (vLLM, Linux/WSL):
    vllm serve <hf-model-id> --max-model-len 16000      # เช่น โมเดล Typhoon OCR จาก huggingface.co/scb10x (ตรวจชื่อรุ่นล่าสุด)
    python run_local_vlm.py pages ocr_typhoon --model <hf-model-id> --base-url http://localhost:8000/v1 --mode ocr

--mode ocr  : ให้โมเดลถอดข้อความทั้งหน้า (ตารางเป็นแถว) → ไฟล์ {"text":...} ใช้กับ rules.py / codes.py / items.py ได้ทันที (เงื่อนไข "OCR ไทยแบบ VLM")
--mode json : ให้โมเดลตอบเป็น JSON ตาม schema เดียวกับ extract_vlm.py (เงื่อนไข "VLM โอเพนซอร์ส" เทียบกับ VLM เชิงพาณิชย์)
ทุกเงื่อนไขใช้ภาพชุดเดียวกัน (pages/g-NN.png), temperature 0, บันทึกเวลา/หน้า
"""
import argparse, base64, glob, html, io, json, os, re, time
from openai import OpenAI
from PIL import Image

OCR_PROMPT = ("ถอดข้อความทั้งหมดในภาพเอกสารนี้ตามที่เห็นจริง ภาษาไทยและอังกฤษ "
              "ตารางให้เขียนทีละแถว หนึ่งแถวต่อหนึ่งบรรทัด คั่นช่องด้วยช่องว่าง ห้ามแต่งเติมหรือสรุป")
JSON_PROMPT = ("ภาพนี้คือหน้าเอกสารซื้อของ<BUYER_NAME> (ผู้ซื้อ เลขผู้เสียภาษี <BUYER_TAX_ID>) "
               "ตอบเป็น JSON เท่านั้น มีคีย์: invoice_no, date (dd/mm/yyyy พ.ศ.), seller_name, seller_taxid, seller_branch, "
               "base, vat, total, items (code, description, qty, unit, unit_price, discount, amount), uncertain_fields "
               "ใช้ข้อมูลของผู้ขายตามที่พิมพ์ ห้ามเดา ถ้าไม่มีรหัสสินค้าให้ใส่ \"\"")


def html_to_text(s):
    """โมเดล OCR บางตัวตอบตารางเป็น HTML/Markdown → แปลงเป็นแถวข้อความ"""
    s = re.sub(r"</t[dh]>\s*<t[dh][^>]*>", " ", s, flags=re.I)
    s = re.sub(r"</tr>", "\n", s, flags=re.I)
    s = re.sub(r"<[^>]+>", " ", s)
    s = re.sub(r"^\s*\|?\s*-{3,}.*$", "", s, flags=re.M)
    s = s.replace("|", " ")
    return html.unescape(re.sub(r"[ \t]+", " ", s)).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("pages"); ap.add_argument("out")
    ap.add_argument("--model", required=True); ap.add_argument("--mode", choices=["ocr", "json"], default="ocr")
    ap.add_argument("--base-url", default="http://localhost:11434/v1"); ap.add_argument("--max-side", type=int, default=1800)
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    cli = OpenAI(base_url=a.base_url, api_key=os.environ.get("OPENAI_API_KEY", "local"))
    for f in sorted(glob.glob(os.path.join(a.pages, "g-*.png"))):
        p = int(os.path.basename(f)[2:4]); dst = f"{a.out}/p{p:02d}.json"
        if os.path.exists(dst): continue
        im = Image.open(f).convert("RGB"); im.thumbnail((a.max_side, a.max_side))
        b = io.BytesIO(); im.save(b, "PNG"); url = "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()
        t = time.time()
        r = cli.chat.completions.create(model=a.model, temperature=0, max_tokens=4096, messages=[{"role": "user", "content": [
            {"type": "image_url", "image_url": {"url": url}}, {"type": "text", "text": OCR_PROMPT if a.mode == "ocr" else JSON_PROMPT}]}])
        out = r.choices[0].message.content or ""
        rec = {"page": p, "sec": time.time() - t, "model": a.model, "mode": a.mode}
        if a.mode == "ocr":
            rec["text"] = html_to_text(out)
        else:
            m = re.search(r"\{.*\}", out, re.S)
            try: rec["data"] = json.loads(m.group(0)) if m else None
            except json.JSONDecodeError: rec["data"] = None
            rec["raw"] = out
        json.dump(rec, open(dst, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(p, round(rec["sec"], 1), flush=True)


if __name__ == "__main__":
    main()
