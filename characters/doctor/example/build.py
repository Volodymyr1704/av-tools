import json, os, subprocess, sys, soundfile as sf, numpy as np
EST=[4.3,6.9,7.5,6.5,10,11,9,4.5]
segs=[]
for k in range(8):
    f=f"seg{k}.wav"
    segs.append(sf.read(f)[0] if os.path.exists(f) else None)
SR=48000; START=1.75; GAP=0.45
T=[];t=START
for k,s in enumerate(segs):
    d=len(s)/SR if s is not None else EST[k]; T.append([round(t,2),round(d,2)]); t+=d+GAP
la,_=sf.read("laughA.wav"); lb,_=sf.read("laughB.wav")
def st(x): return x if x.ndim==2 else np.stack([x,x],1)
la,lb=st(la),st(lb)
endL=T[-1][0]+T[-1][1]+0.15
TOT=round(endL+len(lb)/SR+0.6,2)
out=np.zeros((int(TOT*SR)+SR,2))
def put(x,at,g=1.0): i=int(at*SR); out[i:i+len(x)]+=st(x)*g
put(la,0,0.8)
for (a,_),s in zip(T,segs):
    if s is not None: put(s,a)
put(lb,endL,0.8)
out=out[:int(TOT*SR)]
sf.write("vo.wav",out,SR)
subprocess.run(["python3","/opt/av-tools/lipsync.py","vo.wav","env.json"],check=True)
V=json.load(open("env.json"))
LAU=[[0,2.1],[round(endL,2),round(endL+len(lb)/SR-0.3,2)]]
json.dump({"T":T,"TOT":TOT,"LAU":LAU},open("timing.json","w"))
h=open("scene.tpl.html").read()
h=h.replace("__DOC__",open("/opt/av-tools/characters/doctor/doctor.svg.part").read()).replace("__DOCJS__",open("/opt/av-tools/characters/doctor/doctor.js").read())
h=h.replace("__T__",json.dumps(T)).replace("__TOT__",str(TOT)).replace("__V__",json.dumps(V)).replace("__LAU__",json.dumps(LAU))
open("scene.html","w").write(h)
print("T",T,"TOT",TOT,"missing",[k for k,s in enumerate(segs) if s is None])
