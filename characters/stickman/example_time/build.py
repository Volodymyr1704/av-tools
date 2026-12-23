import json, os, subprocess, soundfile as sf, numpy as np
S=json.load(open("script.json")); N=len(S)
segs=[sf.read(f"seg{k}.wav")[0] if os.path.exists(f"seg{k}.wav") else None for k in range(N)]
SR=48000; T=[]; t=0.1
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else len(S[k]["t"])*0.075/S[k]["sp"]; T.append([round(t,2),round(d,2)]); t+=d+S[k]["gap"]
TOT=round(T[-1][0]+T[-1][1]+1.3,2)
out=np.zeros((int(TOT*SR)+SR,2))
for k,((a,_),s) in enumerate(zip(T,segs)):
    if s is None: continue
    s=s if s.ndim==2 else np.stack([s,s],1); g=1.05 if S[k]["st"]=="W" else 1.0; i=int(a*SR); out[i:i+len(s)]+=s*g
sf.write("vo.wav",out[:int(TOT*SR)],SR)
subprocess.run(["python3","/opt/av-tools/lipsync.py","vo.wav","env.json"],check=True,capture_output=True)
V=json.load(open("env.json"))
A={"ost":("останавл",0,1,.35),"vdoh":("вдох",1,1,.75),"kofe":("кофе",2,1,.33),"nach":("начальник",2,1,.62),
"vrem":("время",3,1,.3),"vozd":("воздух",3,1,.55),"vdoxn":("вдохнуть",3,1,.72),"shest":("шестьдесят|60",4,1,.65),"nav":("навсегда",5,1,.8),
"spis":("списал",6,1,.52),"dv":("двадцать|20",6,1,.8),"pizz":("пиццу",7,1,.18),"tri":("тридцать|30",7,1,.33),"usy":("нарисовал",7,1,.5),"des":("десять|10",7,1,.9),
"sh8":("щелчок|щёлчок",8,1,.42),"bet":("бьёт|бьет",8,1,.68),"bog":("бог",9,1,.45),"mal":("выбегает",10,1,.4),"mch":("мяч",10,1,.85),
"sh12":("щелчок|щёлчок",12,1,.05),"sor":("сорок|40",13,1,.15),"tri2":("тридцать|30",13,1,.5),"sh60":("шестьдесят|60",13,1,.88),"proe":("проедет",14,1,.68),
"od":("один|1",15,1,.02),"dva":("два|2",15,1,.42),"chto":("что",15,1,.75)}
W=json.load(open("words.json"))["words"] if os.path.exists("words.json") else []
K={}
for n,(w,sg,occ,fr) in A.items():
    lo,hi=T[sg][0]-0.5,T[sg][0]+T[sg][1]+0.3
    hits=[x["s"] for x in W if lo<=x["s"]<=hi and any(x["w"].strip(".,!?—…:«»").lower().startswith(a) for a in w.split("|"))]
    K[n]=round(hits[occ-1],2) if len(hits)>=occ else round(T[sg][0]+T[sg][1]*fr,2)
    if W and len(hits)<occ: print("fallback",n)
json.dump({"T":T,"TOT":TOT,"K":K},open("timing.json","w"))
h=open("scene.tpl.html").read()
for a,b in [("__T__",json.dumps(T)),("__TOT__",str(TOT)),("__V__",json.dumps(V)),("__K__",json.dumps(K))]: h=h.replace(a,b)
open("scene.html","w").write(h)
print("T",T,"TOT",TOT,"missing",[k for k,s in enumerate(segs) if s is None])
