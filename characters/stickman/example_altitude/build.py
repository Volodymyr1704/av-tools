import json, os, soundfile as sf, numpy as np, subprocess
S=json.load(open("script.json")); N=len(S); SR=48000
segs=[sf.read(f"seg{k}.wav")[0] if os.path.exists(f"seg{k}.wav") else None for k in range(N)]
T=[]; t=.35
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else len(S[k]["t"])*.07/S[k]["sp"]; T.append([round(t,2),round(d,2)]); t+=d+S[k]["gap"]
TOT=round(T[-1][0]+T[-1][1]+1.6,2); out=np.zeros((int(TOT*SR)+SR,2))
for (a,_),s in zip(T,segs):
    if s is None: continue
    s=s if s.ndim==2 else np.stack([s,s],1); i=int(a*SR); out[i:i+len(s)]+=s
sf.write("vo.wav",out[:int(TOT*SR)],SR); json.dump([0],open("env.json","w"))
A={"shirt":("t-shirt|t|shirt|tshirt",1,1,.05),"shorts":("shorts",1,1,.4),"ice":("ice",1,1,.7),"starts":("starts",2,1,.65),"hundred":("one|hundred|100",3,1,.02),"never":("never",3,1,.42),"getoff":("get",3,1,.85),
"bored":("bored",4,1,.75),"stupid":("stupid",5,1,.7),"spit":("saliva",6,1,.55),"boil":("boil",6,1,.88),"howlong":("how",7,1,.3),"last":("would",7,1,.55),
"tank":("tank",9,1,.75),"clothes":("clothes",10,1,.7),"whatever":("whatever",11,1,.42),"trust":("trust",11,1,.72),"five":("five|5",12,1,.4),"fifteenh":("1500|1,500",13,1,.3),"nothing":("nothing",13,1,.75),
"denver":("denver",14,1,.12),"air":("air",14,1,.2),"sixth":("sixth",14,1,.35),"tired":("tired",14,1,.55),"chips":("chips",14,1,.8),"pillow":("pillow",14,1,.93),"finish":("finish",15,1,.15),"regret":("regret",15,1,.6),"care":("care",16,1,.75)}
W=json.load(open("words.json"))["words"] if os.path.exists("words.json") else []; K={}
for n,(w,sg,occ,fr) in A.items():
    lo,hi=T[sg][0]-.25,sum(T[sg])+.2; hits=[x["s"] for x in W if lo<=x["s"]<=hi and any(x["w"].strip(".,!?—'\"").lower().startswith(q) for q in w.split("|"))]
    K[n]=round(hits[occ-1],2) if len(hits)>=occ else round(T[sg][0]+T[sg][1]*fr,2)
    if W and len(hits)<occ: print("оценка вместо слова:",n,K[n])
json.dump({"T":T,"TOT":TOT,"K":K},open("timing.json","w")); subprocess.run(["python3","mktpl.py"],check=True)
h=open("scene.tpl.html").read()
for a,b in [("__T__",json.dumps(T)),("__TOT__",str(TOT)),("__V__","[]"),("__K__",json.dumps(K))]: h=h.replace(a,b)
open("scene.html","w").write(h); print("длина",TOT,"нет озвучки",[k for k,s in enumerate(segs) if s is None])
