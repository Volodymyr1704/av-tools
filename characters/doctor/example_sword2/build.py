import json, os, subprocess, soundfile as sf, numpy as np
N=12; EST=[4,4.5,5.5,7,6.5,8,7,9,7.5,6.5,16,8]
segs=[sf.read(f"seg{k}.wav")[0] if os.path.exists(f"seg{k}.wav") else None for k in range(N)]
SR=48000; START=0.15; GAP=0.35
T=[];t=START
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else EST[k]; T.append([round(t,2),round(d,2)]); t+=d+GAP
TOT=round(T[-1][0]+T[-1][1]+1.8,2)
out=np.zeros((int(TOT*SR)+SR,2))
for (a,_),s in zip(T,segs):
    if s is None: continue
    s=s if s.ndim==2 else np.stack([s,s],1); i=int(a*SR); out[i:i+len(s)]+=s
sf.write("vo.wav",out[:int(TOT*SR)],SR)
subprocess.run(["python3","/opt/av-tools/lipsync.py","vo.wav","env.json"],check=True,capture_output=True)
V=json.load(open("env.json"))
A={"cm":("сантиметр",0,.45),"aor":("аорту",0,.85),"dva":("два",1,.15),"go":("пошло",1,.85),
"adr":("адреналин",2,.2),"plo":("плохо",2,.9),"ruka":("рука",3,.03),"nel":("нельзя",3,.22),"prob":("пробка",3,.5),"vyt":("вытащишь",3,.65),"hly":("хлынет",3,.85),
"idesh":("идёшь|идешь",4,.08),"p120":("сто|120",4,.3),"ranu":("рану",4,.95),"otk":("отключает",5,.3),"mozg":("мозг",5,.5),"nem":("немеют",5,.7),"bel":("белеет",5,.82),
"chas":("час",6,.03),"zh":("жажда",6,.15),"ruch":("ручей",6,.32),"nel6":("нельзя",6,.42),"podk":("подкашиваются",7,.08),"loz":("ложишься",7,.2),"leg":("легче",7,.55),"ruk7":("руку",7,.85),
"dvl":("два|2",8,.2),"ser":("сереет",8,.35),"tun":("туннель",8,.5),"gib":("гибели",8,.95),"kop":("копыт",9,.15),"nash":("нашли",9,.3),"umer":("умер",9,.8),
"y1403":("тысяча|1403",10,.08),"lico":("лицо",10,.25),"p15":("пятнадцати|15",10,.4),"shch":("щипцы",10,.65),"vyzh":("выжил",10,.8),"genr":("генрих",10,.95),
"nv":("вытаскивай",11,.15),"pr":("прижми",11,.3),"lg":("ляг",11,.45),"s112":("сто|112",11,.6),"q":("вытащил",11,.85)}
W=json.load(open("words.json"))["words"] if os.path.exists("words.json") else []
K={}
for n,(w,sg,fr) in A.items():
    lo,hi=T[sg][0]-0.3,T[sg][0]+T[sg][1]+0.3
    hits=[x["s"] for x in W if lo<=x["s"]<=hi and any(x["w"].strip(".,!?—…:").lower().startswith(a) for a in w.split("|"))]
    K[n]=round(hits[0],2) if hits else round(T[sg][0]+T[sg][1]*fr,2)
    if not hits and W: print("fallback",n)
json.dump({"T":T,"TOT":TOT,"K":K},open("timing.json","w"))
h=open("scene.tpl.html").read()
h=h.replace("__DOC__",open("/opt/av-tools/characters/doctor/doctor.svg.part").read()).replace("__DOCJS__",open("/opt/av-tools/characters/doctor/doctor.js").read())
for a,b in [("__T__",json.dumps(T)),("__TOT__",str(TOT)),("__V__",json.dumps(V)),("__K__",json.dumps(K))]: h=h.replace(a,b)
open("scene.html","w").write(h)
print("T",T,"TOT",TOT,"missing",[k for k,s in enumerate(segs) if s is None])
