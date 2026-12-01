import easyocr, json, time, glob, os, sys
out, src = sys.argv[1], sys.argv[2]; os.makedirs(out, exist_ok=True)
r = easyocr.Reader(['th','en'], gpu=False, download_enabled=False, verbose=False)
for f in sorted(glob.glob(os.path.join(src,'g-*.png'))):
    p = int(f.split('-')[-1][:2]); dst = f"{out}/p{p:02d}.json"
    if os.path.exists(dst): continue
    t = time.time(); res = r.readtext(f, detail=1, paragraph=False, canvas_size=1800)
    json.dump({"page": p, "sec": time.time()-t, "lines": [{"box": [[float(x) for x in pt] for pt in b], "text": s, "conf": float(c)} for b, s, c in res]}, open(dst,'w'), ensure_ascii=False)
    print(p, round(time.time()-t,1), flush=True)
