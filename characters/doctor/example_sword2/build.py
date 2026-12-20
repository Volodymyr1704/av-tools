import json, os, subprocess, soundfile as sf, numpy as np
N=13; EST=[3.8,5,3.8,4.8,6.1,5.9,7.2,6.1,7.8,7.1,5.2,16,2]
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
A={"cm":("сантиметр",0,.45),"aor":("аорту",0,.85),"dva":("два",2,.15),"go":("пошло",2,.85),
"adr":("адреналин",3,.2),"plo":("плохо",3,.9),"ruka":("рука",4,.03),"nel":("нельзя",4,.22),"prob":("пробка",4,.5),"vyt":("вытащишь",4,.65),"hly":("хлынет",4,.85),
"idesh":("идёшь|идешь",5,.08),"p120":("сто|120",5,.3),"ranu":("рану",5,.95),"otk":("отключает",6,.3),"mozg":("мозг",6,.5),"nem":("немеют",6,.7),"bel":("белеет",6,.82),
"chas":("час",7,.03),"zh":("жажда",7,.15),"ruch":("ручей",7,.32),"nel6":("нельзя",7,.42),"podk":("подкашиваются",8,.08),"loz":("ложишься",8,.2),"leg":("легче",8,.55),"ruk7":("руку",8,.85),
"dvl":("два|2",9,.2),"ser":("сереет",9,.35),"tun":("туннель",9,.5),"gib":("гибели",9,.95),"kop":("копыт",10,.15),"nash":("нашли",10,.3),"umer":("умер",10,.8),
"y1403":("тысяча|1403",11,.08),"lico":("лицо",11,.25),"p15":("пятнадцати|15",11,.4),"shch":("щипцы",11,.65),"vyzh":("выжил",11,.8),"genr":("генрих",11,.95),
"q":("вытащил",12,.3),"rz":("разбойник",1,.35),"kosh":("кошел",1,.55),"otk1":("отказал",1,.75),"ud":("ударил",1,.92)}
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
