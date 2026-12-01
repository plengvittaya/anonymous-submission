"""Typhoon OCR 2 (local llama.cpp) with token log-probabilities and deterministic decoding.
Same output format as run_typhoon2.py plus: "lp_mean", "lp_min", "n_tokens", "temperature".
Usage:  python run_typhoon2_lp.py <pages_dir> <out_dir> --base-url http://localhost:8080/v1 --model typhoon-ocr2
"""
import argparse, glob, html, json, os, re, time
from PIL import Image

CAPTURE = {}
DEBUG = {"done": False}
import typhoon_ocr2.client as _tc                # typhoon_ocr2 0.2.0 posts JSON with httpx in TyphoonOCR._post
_orig_post = _tc.TyphoonOCR._post


def _patched_post(self, url, body, final=None):
    if url.endswith("/chat/completions"):
        body = dict(body); body["temperature"] = 0.0; body["logprobs"] = True; body["top_logprobs"] = 1
    d = _orig_post(self, url, body, final)
    if url.endswith("/chat/completions"):
        lps = []
        try:
            lps = [t["logprob"] for t in (d["choices"][0].get("logprobs") or {}).get("content") or [] if t.get("logprob") is not None]
        except Exception:
            pass
        CAPTURE["lps"] = lps
        if not DEBUG["done"]:
            DEBUG["done"] = True
            lp = (d.get("choices") or [{}])[0].get("logprobs") if isinstance(d, dict) else None
            open("lp_debug.txt", "w", encoding="utf8").write(f"n_logprobs={len(lps)}\nlogprobs_sample={str(lp)[:600]}\n")
    return d


_tc.TyphoonOCR._post = _patched_post
from typhoon_ocr2 import TyphoonOCR  # noqa: E402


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
    ap.add_argument("--model", default="typhoon-ocr2")
    ap.add_argument("--base-url", default="http://localhost:8080/v1")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True)
    ocr = TyphoonOCR(base_url=a.base_url, model=a.model, version="v2", upscale=True, max_workers=1)
    for f in sorted(glob.glob(os.path.join(a.pages, "g-*.png"))):
        p = int(os.path.basename(f)[2:4]); dst = f"{a.out}/p{p:02d}.json"
        if os.path.exists(dst): continue
        CAPTURE["lps"] = []; t = time.time()
        res = ocr.parse(Image.open(f).convert("RGB"), keep_header_footer=True)[0]
        lps = CAPTURE.get("lps") or []
        rec = {"page": p, "sec": time.time() - t, "model": a.model, "temperature": 0.0,
               "text": html_to_text(res.markdown or ""), "markdown": res.markdown, "elements": res.elements,
               "truncated": res.truncated, "n_tokens": len(lps),
               "lp_mean": (sum(lps) / len(lps)) if lps else None, "lp_min": min(lps) if lps else None}
        json.dump(rec, open(dst, "w", encoding="utf8"), ensure_ascii=False, indent=1)
        print(p, round(rec["sec"], 1), "lp_mean=%s" % (None if rec["lp_mean"] is None else round(rec["lp_mean"], 3)), flush=True)


if __name__ == "__main__":
    main()
