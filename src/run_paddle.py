import json, time, glob, os, sys
import numpy as np
from PIL import Image
from rapidocr import RapidOCR
E_ = os.environ.get('PP_ENGINES', 'engines')
def engine(threads=1):
    return RapidOCR(params={'Det.model_path': f'{E_}/ch_PP-OCRv5_det_mobile.onnx', 'Rec.model_path': f'{E_}/th_PP-OCRv5_rec_mobile.onnx',
        'Rec.rec_keys_path': f'{E_}/ppocrv5_th_dict.txt', 'Global.use_cls': False, 'Global.log_level': 'warning',
        'Det.limit_side_len': 1536, 'Det.limit_type': 'max',
        'EngineConfig.onnxruntime.intra_op_num_threads': threads, 'EngineConfig.onnxruntime.inter_op_num_threads': 1})
if __name__ == '__main__':
    out, src = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True); ocr = engine()
    for f in sorted(glob.glob(os.path.join(src, 'g-*.png'))):
        p = int(f.split('-')[-1][:2]); dst = f'{out}/p{p:02d}.json'
        if os.path.exists(dst): continue
        img = np.array(Image.open(f).convert('L')); h, w = img.shape
        t = time.time(); r = ocr(img)
        lines = [{'box': [[float(x) for x in pt] for pt in b], 'text': s, 'conf': float(c)} for b, s, c in zip(r.boxes if r.boxes is not None else [], r.txts or [], r.scores or [])]
        json.dump({'page': p, 'sec': time.time() - t, 'w': w, 'h': h, 'lines': lines}, open(dst, 'w'), ensure_ascii=False)
        print(p, round(time.time() - t, 1), len(lines), flush=True)
