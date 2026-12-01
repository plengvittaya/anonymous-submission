"""Photo pre-processing for invoice photos: page crop + perspective, 90-degree orientation, fine deskew.
Pure OpenCV/numpy; the OCR callable is injected so the module is testable without a model."""
import numpy as np, cv2

def order_quad(p):
    p = np.asarray(p, dtype=np.float32).reshape(4, 2); s = p.sum(1); d = np.diff(p, axis=1).ravel()
    return np.array([p[s.argmin()], p[d.argmin()], p[s.argmax()], p[d.argmax()]], dtype=np.float32)  # tl,tr,br,bl

def find_page(gray, min_frac=0.25):
    """Return the 4 corners of the largest bright quadrilateral (the sheet), or None."""
    h, w = gray.shape; sc = 800 / max(h, w); s = cv2.resize(gray, None, fx=sc, fy=sc)
    s = cv2.GaussianBlur(s, (5, 5), 0)
    _, b = cv2.threshold(s, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)
    b = cv2.morphologyEx(b, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    cs, _ = cv2.findContours(b, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    if not cs: return None
    c = max(cs, key=cv2.contourArea)
    if cv2.contourArea(c) < min_frac * s.shape[0] * s.shape[1]: return None
    hull = cv2.convexHull(c); peri = cv2.arcLength(hull, True); q = None
    for eps in (0.01, 0.02, 0.03, 0.05):
        a = cv2.approxPolyDP(hull, eps * peri, True)
        if len(a) == 4: q = a.reshape(4, 2); break
    if q is None: q = cv2.boxPoints(cv2.minAreaRect(hull))
    return order_quad(q / sc)

def warp_page(gray, quad):
    tl, tr, br, bl = quad
    W = int(max(np.linalg.norm(tr - tl), np.linalg.norm(br - bl))); H = int(max(np.linalg.norm(bl - tl), np.linalg.norm(br - tr)))
    if W < 200 or H < 200: return gray
    M = cv2.getPerspectiveTransform(quad, np.float32([[0, 0], [W - 1, 0], [W - 1, H - 1], [0, H - 1]]))
    return cv2.warpPerspective(gray, M, (W, H), borderValue=255)

def skew_angle(gray, rng=8.0, step=0.25):
    s = cv2.resize(gray, None, fx=0.25, fy=0.25)
    b = (cv2.adaptiveThreshold(s, 255, cv2.ADAPTIVE_THRESH_MEAN_C, cv2.THRESH_BINARY_INV, 25, 15) > 0).astype(np.float32)
    h, w = b.shape; best = (0.0, -1.0)
    for t in np.arange(-rng, rng + 1e-9, step):
        r = cv2.warpAffine(b, cv2.getRotationMatrix2D((w / 2, h / 2), t, 1), (w, h)); v = r.sum(1).var()
        if v > best[1]: best = (float(t), v)
    return best[0]

def rotate(gray, deg):
    h, w = gray.shape; return cv2.warpAffine(gray, cv2.getRotationMatrix2D((w / 2, h / 2), deg, 1), (w, h), borderValue=255)

def wide_fraction(lines):
    if not lines: return 1.0
    f = [np.linalg.norm(np.subtract(l['box'][1], l['box'][0])) > np.linalg.norm(np.subtract(l['box'][3], l['box'][0])) for l in lines]
    return float(np.mean(f))

def upright(gray, ocr, dewarp=True):
    """ocr(np.ndarray) -> list of {'box','text','conf'}. Returns (image, lines, info).
    Orientation: text boxes wider than tall -> 0/180, else 90/270; the pair is resolved by mean recognition confidence."""
    info = {'page': False}
    if dewarp:
        q = find_page(gray)
        if q is not None: gray = warp_page(gray, q); info['page'] = True
    l0 = ocr(gray); cands = (0, 2) if wide_fraction(l0) >= 0.5 else (1, 3); best = None
    for k in cands:
        a = np.ascontiguousarray(np.rot90(gray, k)); t = skew_angle(a); a = rotate(a, t) if abs(t) > 0.1 else a
        L = l0 if (k == 0 and abs(t) <= 0.1) else ocr(a)
        sc = float(np.mean([l['conf'] for l in L])) if L else 0.0
        if best is None or sc > best[0]: best = (sc, k, t, a, L)
    sc, k, t, a, L = best; info.update(rot=k * 90, skew=t, conf=sc)
    return a, L, info
