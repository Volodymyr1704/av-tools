import json, os, subprocess, soundfile as sf, numpy as np
EST=[6.87,3.2,11,8,9,8,9,6.5]
segs=[sf.read(f"seg{k}.wav")[0] if os.path.exists(f"seg{k}.wav") else None for k in range(8)]
SR=48000; START=0.2; GAP=0.4
T=[];t=START
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else EST[k]; T.append([round(t,2),round(d,2)]); t+=d+GAP
TOT=round(T[-1][0]+T[-1][1]+2.0,2)
out=np.zeros((int(TOT*SR)+SR,2))
for (a,_),s in zip(T,segs):
    if s is None: continue
    s=s if s.ndim==2 else np.stack([s,s],1); i=int(a*SR); out[i:i+len(s)]+=s
sf.write("vo.wav",out[:int(TOT*SR)],SR)
subprocess.run(["python3","/opt/av-tools/lipsync.py","vo.wav","env.json"],check=True,capture_output=True)
V=json.load(open("env.json"))
# якорные слова: имя -> (слово, номер вхождения, сегмент, доля-запаска)
A={"stop0":("остановится",1,0,0.25),"t30":("30|тридцат",1,0,0.45),"vsp":("работать",1,0,0.55),"stop":("остановилось",1,2,0.35),"gamma":("всплеск",1,2,0.65),"vspom":("вспоминаем",1,2,0.92),
   "prokr":("прокручивает",1,3,0.3),"odin":("один",1,3,0.65),"str":("страннее",1,3,0.9),"aktiv":("активнее",1,4,0.75),
   "vsp2":("вспыхнул",1,5,0.6),"appar":("аппарата",1,5,0.9),"zhut":("жуткое",1,6,0.15),"sluh":("Слух",1,6,0.35),"zvuk":("звуки",1,6,0.95),
   "govori":("говори",1,7,0.35),"slysh":("слышит",1,7,0.7),"podp":("Подпишись",1,7,0.88)}
W=json.load(open("words.json"))["words"] if os.path.exists("words.json") else []
K={}
for n,(w,occ,sg,fr) in A.items():
    lo,hi=T[sg][0]-0.3,T[sg][0]+T[sg][1]+0.3
    hits=[x["s"] for x in W if lo<=x["s"]<=hi and any(x["w"].strip(".,!?—…").lower().startswith(a.lower()) for a in w.split("|"))]
    K[n]=round(hits[occ-1],2) if len(hits)>=occ else round(T[sg][0]+T[sg][1]*fr,2)
json.dump({"T":T,"TOT":TOT,"K":K},open("timing.json","w"))
h=open("scene.tpl.html").read()
h=h.replace("__DOC__",open("/opt/av-tools/characters/doctor/doctor.svg.part").read()).replace("__DOCJS__",open("/opt/av-tools/characters/doctor/doctor.js").read())
for a,b in [("__T__",json.dumps(T)),("__TOT__",str(TOT)),("__V__",json.dumps(V)),("__LAU__","[]"),("__K__",json.dumps(K))]: h=h.replace(a,b)
open("scene.html","w").write(h)
print("T",T,"TOT",TOT,"missing",[k for k,s in enumerate(segs) if s is None]); print("K",K)
