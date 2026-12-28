"""Sensitivity of M4 product-code extraction to the re-read confidence cut-off (Section 3.5; Table S4).
Usage: python threshold_sweep.py 0.85 0.70 0.80 0.90 0.95  (set IMG_DIR to the 200-dpi pages; output sweep.json)
"""
import os,sys,re,json
from collections import Counter
sys.path.insert(0,os.getcwd())
import numpy as np
from PIL import Image
from rapidocr import RapidOCR
import eval2 as E, codes as C, rules
E.ROOT=os.getcwd()
EN=os.environ.get('PP_ENGINES','engines')  # folder with ch_PP-OCRv5_det_mobile.onnx and th_PP-OCRv5_rec_mobile.onnx
REC=RapidOCR(params={'Det.model_path':f'{EN}/ch_PP-OCRv5_det_mobile.onnx','Rec.model_path':f'{EN}/th_PP-OCRv5_rec_mobile.onnx','Global.use_cls':False,'Global.log_level':'warning','Det.limit_side_len':1536,'Det.limit_type':'max','EngineConfig.onnxruntime.intra_op_num_threads':2,'EngineConfig.onnxruntime.inter_op_num_threads':1})
IMG=os.environ['IMG_DIR']
cache={}
def m4(lines,img,p,th):
    out=[]
    for tok,box,conf in C.layout_candidates(lines):
        is_ean=re.fullmatch(r"\d{12,14}",tok)
        need=(is_ean and not C.ean_ok(tok)) or conf<th
        if box is None or not need: out.append(tok); continue
        k=(p,tok,str(box))
        if k not in cache: cache[k]=C.reread_vote(img,box,REC)
        reads=[tok]+cache[k]
        valid=[r for r in reads if C.ean_ok(r)] if is_ean else []
        if valid: out.append(Counter(valid).most_common(1)[0][0])
        else:
            best,n=Counter(reads).most_common(1)[0]; out.append(best if n>=3 else tok)
    return C.harmonize(out)
res={}
for th in [float(x) for x in sys.argv[1:]]:
    tp=npred=ng=ok=0; nre=0
    for b in E.B:
        g=E.GTC.get(b["pages"][0],[]); pc=[]; txts=[]
        for p in b["pages"]:
            t,_,lines=E.load("paddle",p); txts.append(t)
            img=np.array(Image.open(os.path.join(IMG,f"g-{p:02d}.png")).convert("L"))
            cs=m4(lines,img,p,th)
            if cs and Counter(cs)==Counter(pc): continue
            pc+=cs
        f=rules.extract("\n".join(txts)); pc=[c for c in pc if c!=f.get("taxid")]
        tp+=sum((Counter(g)&Counter(pc)).values()); npred+=len(pc); ng+=len(g); ok+=Counter(g)==Counter(pc)
    res[th]=dict(P=round(100*tp/npred,1),R=round(100*tp/ng,1),F1=round(200*tp/(npred+ng),1),all_ok=round(100*ok/78,1),tp=tp,npred=npred)
    print(th,res[th],flush=True)
json.dump(res,open('sweep.json','w'))
