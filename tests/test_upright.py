"""Synthetic tests for photo pre-processing (no invoice data, no OCR model)."""
import os, sys, numpy as np, cv2
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))
import upright as U

def page_with_lines(h=1200, w=900):
    a = np.full((h, w), 255, np.uint8)
    for y in range(120, h - 120, 40):
        cv2.line(a, (80, y), (w - 80, y), 0, 6)
    return a

def test_order_quad():
    q = U.order_quad([[10, 90], [100, 0], [0, 0], [90, 100]])
    assert q[0].tolist() == [0, 0] and q[2].tolist() == [90, 100]

def test_find_page_on_dark_background():
    bg = np.full((1000, 1400), 40, np.uint8)
    pts = np.array([[300, 120], [1100, 160], [1050, 900], [260, 860]], np.int32)
    cv2.fillPoly(bg, [pts], 245)
    q = U.find_page(bg)
    assert q is not None
    assert np.abs(q - U.order_quad(pts)).max() < 15

def test_skew_angle_recovers_rotation():
    a = U.rotate(page_with_lines(), 3.0)
    t = U.skew_angle(a)
    assert abs(t + 3.0) <= 0.5

def test_wide_fraction():
    wide = {'box': [[0, 0], [100, 0], [100, 10], [0, 10]]}
    tall = {'box': [[0, 0], [10, 0], [10, 100], [0, 100]]}
    assert U.wide_fraction([wide, wide, tall]) > 0.5
    assert U.wide_fraction([tall, tall]) == 0.0

def test_upright_picks_rotation_with_best_confidence():
    a = np.full((300, 600), 255, np.uint8)
    def fake_ocr(img):  # boxes are 'tall' on the input, confidence high only when the image is landscape-turned-portrait
        h, w = img.shape
        box = [[0, 0], [10, 0], [10, 100], [0, 100]] if w > h else [[0, 0], [100, 0], [100, 10], [0, 10]]
        return [{'box': box, 'text': 'x', 'conf': 0.9 if (h > w) else 0.5}]
    _, L, info = U.upright(a, fake_ocr, dewarp=False)
    assert info['rot'] in (90, 270) and L[0]['conf'] == 0.9
