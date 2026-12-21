import json, os, subprocess, soundfile as sf, numpy as np
S=json.load(open("script.json")); N=len(S)
segs=[sf.read(f"seg{k}.wav")[0] if os.path.exists(f"seg{k}.wav") else None for k in range(N)]
SR=48000; T=[]; t=0.1
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else len(S[k]["t"])*0.075/S[k]["sp"]; T.append([round(t,2),round(d,2)]); t+=d+S[k]["gap"]
TOT=round(T[-1][0]+T[-1][1]+2.2,2)
out=np.zeros((int(TOT*SR)+SR,2))
for k,((a,_),s) in enumerate(zip(T,segs)):
    if s is None: continue
    s=s if s.ndim==2 else np.stack([s,s],1); g=0.72 if S[k]["st"]=="W" else 1.0; i=int(a*SR); out[i:i+len(s)]+=s*g
sf.write("vo.wav",out[:int(TOT*SR)],SR)
subprocess.run(["python3","/opt/av-tools/lipsync.py","vo.wav","env.json"],check=True,capture_output=True)
V=json.load(open("env.json"))
A={"vdoh":("вдох",0,1,.85),"prov":("провалился",1,1,.15),"vdoh1":("вдох",1,1,.6),"odin":("один|1",2,1,.4),"des":("десять|10",2,1,.48),"odin6":("один|1",2,2,.56),"uton":("утонешь",2,1,.9),
"min":("минута",3,1,.25),"bar":("барахтайся",3,1,.42),"bit":("бить",3,1,.75),"zahl":("захлебн",3,1,.9),
"grud":("грудью",4,1,.45),"nogi":("ноги",4,1,.6),"polzi":("ползи",4,1,.75),"vst":("встанешь",5,1,.1),"prol":("проломится",5,1,.55),
"chas":("час",6,1,.2),"rukav":("рукав",6,1,.4),"primerz":("примёрзнет|примерзнет",6,1,.6),"soz":("сознание",6,1,.8),
"krov":("кровь",7,1,.25),"palc":("пальцы",7,1,.6),"des7":("десять|10",7,1,.9),"drug":("друг",8,1,.85),"der":("держись",9,1,.05),"poln":("полный",10,1,.7),
"ryb":("рыбаки",11,1,.15),"dvad":("двадцать|20",11,1,.35),"vyzh":("выжил",11,1,.5),"legk":("лёгкие|легкие",11,1,.95),"kazhd":("каждый",12,1,.4),"norm":("нормально",13,1,.1),
"kanad":("канадский",14,1,.3),"desy":("десятки",14,1,.6),"odin15":("один|1",15,1,.3),"dva":("два|2",15,1,.55),"chto":("что",15,1,.8)}
W=json.load(open("words.json"))["words"] if os.path.exists("words.json") else []
K={}
for n,(w,sg,occ,fr) in A.items():
    lo,hi=T[sg][0]-0.5,T[sg][0]+T[sg][1]+0.3
    hits=[x["s"] for x in W if lo<=x["s"]<=hi and any(x["w"].strip(".,!?—…:«»").lower().startswith(a) for a in w.split("|"))]
    K[n]=round(hits[occ-1],2) if len(hits)>=occ else round(T[sg][0]+T[sg][1]*fr,2)
    if W and len(hits)<occ: print("fallback",n)
json.dump({"T":T,"TOT":TOT,"K":K},open("timing.json","w"))
h=open("scene.tpl.html").read()
h=h.replace("__DOC__",open("/opt/av-tools/characters/doctor/doctor.svg.part").read()).replace("__DOCJS__",open("/opt/av-tools/characters/doctor/doctor.js").read())
for a,b in [("__T__",json.dumps(T)),("__TOT__",str(TOT)),("__V__",json.dumps(V)),("__K__",json.dumps(K))]: h=h.replace(a,b)
open("scene.html","w").write(h)
print("T",T,"TOT",TOT,"missing",[k for k,s in enumerate(segs) if s is None])
