"""Injected-error test (Section 4.3.3, Table S13). Each digit of each amount of the invoices accepted on Q1 is changed, one digit at a time.
Default: the digit is raised by one (9 becomes 0). ALL_DIGITS=1: it is replaced with each of the nine others, and the output adds the wrong
acceptances that are off by 1 baht or more (off_1_baht) and those among them whose net amount is still printed on the page (off_1_baht_net_printed)."""
import os, sys, json, re, random
S=os.environ['S']; os.environ['BILL_DATA']='data'; os.environ['MANUAL_REPORT']=os.environ['MR']; os.environ['IMG_DIR']=f"{S}/pages"
sys.path.insert(0,os.getcwd())
import eval2 as E, items as I, rules
from eval_items import ref_items
HERE=os.getcwd()
eq=lambda a,b: a is not None and b is not None and abs(a-b)<0.015
def pages(b): return [p for p in b["pages"] if not (len(b["pages"])>1 and "ซ้ำ" in b["note"] and p!=b["pages"][0])]
def judge(txt,b):
    f=rules.extract(txt); hdr=not rules.checks(f)
    its,_=I.extract(txt); sum_ok=False
    for t in [x for x in (f.get("total"),f.get("base")) if x is not None]:
        if its:
            its2,ok=I.reconcile(its,t,t)
            if ok: its,sum_ok=its2,True; break
    ref=ref_items(b); used=set(); m=[]
    for r in ref:
        k=next((j for j,x in enumerate(its) if j not in used and abs(x["amount"]-r["amount"])<0.015),None)
        if k is not None: used.add(k); m.append(k)
    money=eq(f.get("base"),b["base"]) and eq(f.get("vat"),b["vat"]) and eq(f.get("total"),b["total"]) and len(m)==len(ref)==len(its)
    return hdr and sum_ok, money
def off(t,b):
    """Largest difference in baht between the accepted reading and the ground truth, and whether the net amount is printed."""
    f=rules.extract(t); its,_=I.extract(t)
    for z in [x for x in (f.get("total"),f.get("base")) if x is not None]:
        its2,ok=I.reconcile(its,z,z)
        if ok: its=its2; break
    got=[x["amount"] for x in its]; miss=[]
    for r in ref_items(b):
        j=next((j for j,x in enumerate(got) if abs(x-r["amount"])<0.015),None)
        if j is None: miss.append(r["amount"])
        else: got.pop(j)
    miss.sort(); got.sort()
    d=[abs(x-y) for x,y in zip(miss,got)] if len(miss)==len(got) else miss+got
    return max([abs(f[k]-b[k]) for k in ("base","vat","total")]+d), any(abs(x-f["base"])<0.015 for x in rules.find_amounts(t))
AMT=re.compile(r'\d{1,3}(?:,\d{3})*\.\d{2}|\d+\.\d{2}')
STEPS=range(1,10) if os.environ.get("ALL_DIGITS")=="1" else (1,)
res={}
for k,eng in (("M4","paddle"),("M7","typhoon2"),("M6","typhoon")):
    E.ROOT=HERE; tot=acc_wrong=rej=acc_ok=big=big_net=0; nb=0
    for b in E.B:
        txt="\n".join(E.load(eng,p)[0] for p in pages(b))
        a,mo=judge(txt,b)
        if not (a and mo): continue
        nb+=1
        for mt in AMT.finditer(txt):
            s,e=mt.span(); tok=mt.group()
            for i,ch in enumerate(tok):
                if not ch.isdigit(): continue
                for step in STEPS:
                    new=tok[:i]+str((int(ch)+step)%10)+tok[i+1:]
                    t2=txt[:s]+new+txt[e:]
                    a2,m2=judge(t2,b); tot+=1
                    if a2 and not m2:
                        acc_wrong+=1
                        if len(STEPS)>1:
                            m,net=off(t2,b); big+=m>=0.995; big_net+=m>=0.995 and net
                    elif a2: acc_ok+=1
                    else: rej+=1
    res[k]=dict(invoices=nb,mutants=tot,rejected=rej,accepted_correct=acc_ok,accepted_wrong=acc_wrong)
    if len(STEPS)>1: res[k].update(off_1_baht=big,off_1_baht_net_printed=big_net)
    print(k,res[k],flush=True)
json.dump(res,open('inject.json','w'))
