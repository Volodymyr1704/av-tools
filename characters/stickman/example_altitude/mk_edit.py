import json,subprocess
d=json.load(open("timing.json"));T,K,TOT=d["T"],d["K"],d["TOT"];S=[];e=lambda k:sum(T[k])
import os
def a(n,at,v,dur=None):
    f=f"sfx/{n}.wav" if os.path.exists(f"sfx/{n}.wav") else f"sfx/{n}.mp3"; x={"src":f,"at":round(max(0,at),3),"volume":v}
    if dur: x["dur"]=round(dur,2)
    S.append(x)
a("waves",0,.5,T[3][0]-.1)
for k,n in [("shirt","pop"),("shorts","pop2"),("ice","pop")]: a(n,K[k]-.02,.55)
a("rumble",K["starts"]-.25,.75,T[3][0]-K["starts"]+.6); a("boing",K["hundred"]+.12,.35); a("slide",K["never"]-.3,.3); a("wind",K["getoff"]-.6,.45,T[4][0]-K["getoff"]+.4)
a("yawn",K["bored"]+.35,.3); a("wind",T[5][0]-.12,.4,T[6][0]-T[5][0]); a("boing",K["stupid"]+.05,.45)
a("boom",T[6][0]-.12,.55); a("boil",K["spit"]-.3,.75,T[7][0]-K["spit"]+.1)
a("tick",T[7][0]-.1,.6,T[8][0]-T[7][0]); a("stamp",T[8][0]+.05,.6)
a("whoosh",T[9][0]-.15,.3); a("clang",K["tank"]+.12,.4); a("fall",K["tank"]+.2,.18)
a("whoosh",T[10][0]-.15,.3); a("whoosh",K["clothes"]+.1,.45); a("pop2",K["clothes"]+.45,.45)
a("boom",T[11][0]-.05,.4); a("pop",K["whatever"]+.3,.45); a("buzz",K["trust"]-.02,.35); a("stamp",K["trust"],.75)
a("slide",T[12][0]-.1,.28); a("bell",K["five"],.35)
a("pop",K["fifteenh"],.45); a("pop2",K["fifteenh"]+.15,.35); a("pop",K["nothing"],.4)
a("pop2",K["denver"],.4)
for k in range(6): a("pop2",K["air"]-.25+k*.07,.22)
a("fall",K["sixth"]+.1,.2); a("bag",K["chips"]-.05,.6); a("boing",K["pillow"]-.1,.4)
a("crunch",K["finish"]+.2,.7); a("wind",K["regret"]-.1,.6,T[16][0]-K["regret"]); a("teeth",K["regret"]+.35,.5)
a("rumble",T[16][0]+.3,.6,TOT-T[16][0]-.35); a("bell",K["care"],.35)
vol=lambda A:"+".join(f"between(t,{x:.2f},{y:.2f})*{g}" for x,y,g in A)
P=[(0,K["starts"]-.3,.9),(T[3][0],T[5][0]-.1,.9),(T[8][0],T[11][0]-.15,1),(T[13][0]-.1,K["nothing"]-.15,1),(T[14][0],T[15][0]+.1,1),(K["regret"]+1.1,TOT,1)]
D=[(T[5][0]-.1,K["boil"]-.1,1.2),(T[11][0]-.1,T[13][0]-.2,1.1)]
N="loudnorm=I=-18:TP=-2,aresample=48000"
subprocess.run(["ffmpeg","-v","error","-y","-stream_loop","-1","-i","music/pizz.mp3","-stream_loop","-1","-ss","20","-i","music/dark.mp3","-filter_complex",f"[0]{N},volume='{vol(P)}':eval=frame[a];[1]{N},volume='{vol(D)}':eval=frame[b];[a][b]amix=2:normalize=0","-t",str(TOT),"-ac","2","music/bed.wav"],check=True)
json.dump({"preset":"youtube","fps":30,"clips":[{"src":"gfx.mp4","mute":True}],"voice":[{"src":"vo.wav","at":0}],"music":{"src":"music/bed.wav","volume":.36,"duck":True,"fade_in":.05,"fade_out":.6},"sfx":S,"fade_out":.3,"loudness":-14},open("edit.json","w"),indent=1); print(len(S),"звуков")
