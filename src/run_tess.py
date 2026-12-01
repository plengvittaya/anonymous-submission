import subprocess, glob, json, time, sys
out=sys.argv[1]
for f in sorted(glob.glob(__import__('os').path.join(sys.argv[2] if len(sys.argv)>2 else '/tmp/pg','g-*.png'))):
    p=int(f.split('-')[-1][:2]); t=time.time()
    txt=subprocess.run(['tesseract',f,'-','-l','tha+eng','--psm','4'],capture_output=True,text=True).stdout
    json.dump({"page":p,"sec":time.time()-t,"text":txt},open(f"{out}/p{p:02d}.json","w"),ensure_ascii=False)
