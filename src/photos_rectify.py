"""Photo rectifier (development, 2026-12-07): find the paper quadrilateral from edges/contours, warp it to a flat page,
then reuse upright.upright(dewarp=False) for the 90-degree orientation and fine deskew.

Quad search (rectify_quad):
  1. Candidates: Canny edges at three threshold settings on a downscaled copy whose dark print has been wiped by a
     grey closing; contours -> convex hull -> 4-point approxPolyDP. The Otsu quad of upright.find_page (the current
     photos_upright.py page finder) is also a candidate.
  2. A candidate is valid when its area >= MIN_AREA of the frame, all corner angles are within ANGLE_TOL of 90,
     its aspect is between 1:4 and 4:1, and (anti-crop guard) it contains at least TEXT_KEEP of the OCR text boxes
     found on the unwarped photo (box centres; boxes with conf >= 0.5).
  3. Among valid candidates the one with the largest brightness step across its border (mean of a band just inside
     minus a band just outside) wins.
  4. With no valid candidate: the Otsu quad (current behaviour), and with no Otsu quad either: no warp.

Usage: python photos_rectify.py <photos_dir> <out_dir> [mode] [photo_split.csv split | classification.csv]
  mode = rectify (default) | upright  (upright = orientation/deskew only, no page warp)
  Writes <out_dir>/img/g-XX.png (grayscale), <out_dir>/debug/g-XX.jpg (blue = Otsu quad, red = chosen quad)
  and <out_dir>/rectify_info.json. With a classification CSV only rows with class == tax_invoice are processed."""
import sys, os, glob, json, csv
import numpy as np, cv2
from PIL import Image
import upright as U

MIN_AREA, ANGLE_TOL, TEXT_KEEP = 0.20, 25.0, 0.95
SC = 600  # long side of the working copy
ILLUM_NORM = False  # dev v2 tried True (3/13 vs 4/13 on dev): off. Divide the warped page by its smoothed background (shadow removal)


def illum_norm(gray, k=25):
    bg = cv2.morphologyEx(gray, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)); bg = cv2.medianBlur(bg, 21)
    return cv2.divide(gray, bg, scale=255)


def _angles(q):
    a = []
    for i in range(4):
        p0, p1, p2 = q[i - 1], q[i], q[(i + 1) % 4]
        v1, v2 = p0 - p1, p2 - p1
        c = np.dot(v1, v2) / (np.linalg.norm(v1) * np.linalg.norm(v2) + 1e-9)
        a.append(np.degrees(np.arccos(np.clip(c, -1, 1))))
    return a


def _small(gray):
    sc = SC / max(gray.shape); return cv2.resize(gray, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA), sc


def edge_quads(gray):
    """Candidate quads (full-resolution coords, ordered tl,tr,br,bl) from Canny edge contours."""
    s, sc = _small(gray)
    s = cv2.morphologyEx(s, cv2.MORPH_CLOSE, np.ones((9, 9), np.uint8))  # wipe dark print off the bright sheet
    s = cv2.GaussianBlur(s, (5, 5), 0); med = float(np.median(s)); A = s.shape[0] * s.shape[1]; out = []
    for lo, hi in ((0.33 * med, 0.66 * med), (0.15 * med, 0.40 * med), (60, 150)):
        e = cv2.Canny(s, int(max(5, lo)), int(min(255, max(hi, lo + 10))))
        e = cv2.dilate(e, np.ones((3, 3), np.uint8), iterations=2)
        e[0, :] = e[-1, :] = 255; e[:, 0] = e[:, -1] = 255  # a sheet cut by the photo border still closes
        cs, _ = cv2.findContours(e, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        for c in sorted(cs, key=cv2.contourArea, reverse=True)[:15]:
            ca = cv2.contourArea(c)
            if ca < MIN_AREA * A: break
            if ca > 0.97 * A: continue  # the artificial frame itself
            hull = cv2.convexHull(c); peri = cv2.arcLength(hull, True)
            for eps in (0.02, 0.03, 0.04, 0.06):
                a = cv2.approxPolyDP(hull, eps * peri, True)
                if len(a) == 4:
                    out.append(U.order_quad(a.reshape(4, 2) / sc)); break
    return out


def _border_step(gray, q, band=12):
    """Mean brightness of a band just inside the quad minus a band just outside (working scale)."""
    s, sc = _small(gray); m = np.zeros(s.shape, np.uint8)
    cv2.fillConvexPoly(m, np.round(q * sc).astype(np.int32), 1)
    k = np.ones((2 * band + 1, 2 * band + 1), np.uint8)
    inn = (m - cv2.erode(m, k)) > 0; outb = (cv2.dilate(m, k) - m) > 0
    if outb.sum() < 0.15 * inn.sum(): return 0.0  # sheet fills the frame: no outside to compare with
    return float(s[inn].mean() - s[outb].mean())


def rectify_quad(gray, boxes=()):
    """boxes: OCR lines ({'box','conf'}) of the unwarped photo. Returns (quad or None, info)."""
    h, w = gray.shape; otsu = U.find_page(gray)
    pts = np.array([np.mean(l['box'], 0) for l in boxes if l.get('conf', 1) >= 0.5], np.float32).reshape(-1, 2)
    cands = [('edges', q) for q in edge_quads(gray)] + ([('otsu', otsu)] if otsu is not None else [])
    ok, rej = [], []
    for meth, q in cands:
        area = cv2.contourArea(q) / (h * w); ang = _angles(q)
        tl, tr, br, bl = q; W = max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl)); H = max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr))
        keep = float(np.mean([cv2.pointPolygonTest(q.reshape(-1, 1, 2), (float(x), float(y)), False) >= 0 for x, y in pts])) if len(pts) else 1.0
        why = [n for n, bad in (('area', area < MIN_AREA), ('angle', max(abs(x - 90) for x in ang) > ANGLE_TOL),
                                ('aspect', not 0.25 <= W / max(H, 1) <= 4), ('text', keep < TEXT_KEEP)) if bad]
        rec = dict(method=meth, area=round(area, 3), text_kept=round(keep, 3))
        if why: rej.append(dict(rec, why=why)); continue
        ok.append((_border_step(gray, q), meth, q, rec))
    if ok:
        st, meth, q, rec = max(ok, key=lambda t: t[0])
        return q, dict(rec, step=round(st, 1), n_valid=len(ok), rejected=rej)
    if otsu is not None:
        return otsu, dict(method='otsu_fallback', area=round(cv2.contourArea(otsu) / (h * w), 3), rejected=rej)
    return None, dict(method='none', rejected=rej)


def main():
    src, out = sys.argv[1], sys.argv[2]
    mode = sys.argv[3] if len(sys.argv) > 3 else 'rectify'
    keep = None
    if len(sys.argv) > 4:  # photo_split.csv + split name, or photo_classification.csv (tax_invoice rows)
        rows = list(csv.DictReader(open(sys.argv[4], encoding='utf-8')))
        keep = {r['photo'] for r in rows if (r['split'] == sys.argv[5] if 'split' in r else r['class'] == 'tax_invoice')}
    for d in ('img', 'debug'): os.makedirs(os.path.join(out, d), exist_ok=True)
    import run_paddle
    eng = run_paddle.engine()

    def ocr(a):
        r = eng(a)
        return [{'box': [[float(x) for x in pt] for pt in b], 'text': s, 'conf': float(c)}
                for b, s, c in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or [])]

    info = {}
    for f in sorted(glob.glob(os.path.join(src, 'g-*.png'))):
        name = os.path.basename(f)
        if keep is not None and name[:-4] not in keep: continue
        gray = np.array(Image.open(f).convert('L')); inf = {}
        if mode == 'rectify':
            q, inf = rectify_quad(gray, ocr(gray))
            dbg = cv2.cvtColor(gray, cv2.COLOR_GRAY2BGR); o = U.find_page(gray)
            if o is not None: cv2.polylines(dbg, [np.round(o).astype(np.int32)], True, (255, 0, 0), 6)
            if q is not None:
                cv2.polylines(dbg, [np.round(q).astype(np.int32)], True, (0, 0, 255), 4)
                gray = U.warp_page(gray, q); inf['quad'] = np.round(q, 1).tolist()
            if ILLUM_NORM: gray = illum_norm(gray); inf['illum_norm'] = True
            Image.fromarray(dbg[:, :, ::-1]).save(os.path.join(out, 'debug', name[:-4] + '.jpg'), quality=70)  # cv2.imwrite fails on Thai paths
        a, L, ui = U.upright(gray, ocr, dewarp=False)
        inf.update(rot=ui['rot'], skew=ui['skew'], conf=round(ui['conf'], 4), out_wh=[a.shape[1], a.shape[0]])
        Image.fromarray(a).save(os.path.join(out, 'img', name))
        info[name] = inf; print(name, {k: v for k, v in inf.items() if k not in ('quad', 'rejected')}, flush=True)
    json.dump(info, open(os.path.join(out, 'rectify_info.json'), 'w'), indent=1)


if __name__ == '__main__':
    main()
