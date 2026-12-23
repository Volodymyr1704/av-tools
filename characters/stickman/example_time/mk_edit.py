import json,subprocess,shutil,glob,os
tm=json.load(open("timing.json"));T=tm["T"];K=tm["K"];TOT=tm["TOT"];S=[]
F={os.path.basename(os.path.dirname(p)):p for p in glob.glob("sfx/*/*.mp3")}
def a(n,at,v,**k):S.append({"src":F.get(n,f"sfx/{n}.mp3"),"at":round(max(0,at),3),"volume":v,**k})
e=lambda k:T[k][0]+T[k][1]
S12=K["sh12"]+.18
a("office",0,.5,dur=K["ost"]+.1)
a("snap",K["ost"]+.05,1.0,dur=.4); a("stop",K["ost"]+.12,.45,dur=1.2)
a("gasp_breath_1",K["vdoh"]-.3,.6,dur=1.3)
a("tick",T[4][0],.35,dur=T[4][1])
a("heartbeat_2",T[5][0]+.2,.5)
a("pencil",K["spis"],.6,dur=1.3)
a("bite",K["pizz"]+.22,.8,dur=.9)
a("marker",K["usy"]+.1,.55,dur=1.0)
a("whoosh_1",T[8][0],.35); a("snap",K["sh8"]+.12,.9,dur=.4); a("punch",K["bet"]-.14,1.0)
a("ball",K["mal"]-.2,.7); a("horn",e(11)-.1,.5,dur=.8)
a("snap",K["sh12"]+.14,1.0,dur=.4)
a("cinematic_boom_2",K["sh60"]+.28,.5)
a("heartbeat_2",T[14][0]+.1,.5)
a("cinematic_boom_2",K["chto"],.4)
a("tick",K["chto"]+.1,.9,dur=TOT-K["chto"]-.1)
q=glob.glob("music/q/*.mp3")[0]; d=glob.glob("music/d/*.mp3")[0]
# пиццикато: до правила и в разгоне; в стоп-кадре первые 0,9 с и на шёпоте тишина; дрон с перелома
def vol(on): return "+".join(f"between(t,{x:.2f},{y:.2f})*{g}" for x,y,g in on)
A=[(0,K["ost"]+.1,1),(T[2][0]-.1,T[5][0]-.15,.8),(T[6][0]-.3,K["sh8"]+.1,1),(K["bet"]-.1,T[10][0]-.3,1)]
B=[(T[5][0],T[6][0]-.35,.8),(T[10][0]+.6,T[11][0]-.1,.9),(T[11][0]-.1,S12-.05,.45),(T[13][0]-.2,T[14][0]-.1,1.6),(T[14][0]-.1,T[15][0]-.2,.5),(T[15][0]-.2,TOT,1.6)]
N="loudnorm=I=-18:TP=-2,aresample=48000"
subprocess.run(["ffmpeg","-v","error","-y","-stream_loop","-1","-i",q,"-stream_loop","-1","-ss","20","-i",d,"-filter_complex",
 f"[0]{N},volume='{vol(A)}':eval=frame[a];[1]{N},volume='{vol(B)}':eval=frame[b];[a][b]amix=2:normalize=0","-t",str(TOT),"-ac","2","music/bed.wav"],check=True)
json.dump({"preset":"tiktok","clips":[{"src":"gfx.mp4","mute":True}],"voice":[{"src":"vo.wav","at":0}],
 "music":{"src":"music/bed.wav","volume":.4,"duck":True,"fade_in":.05,"fade_out":.1},"sfx":S,
 "captions":{"words":"words.json","style":"reels","pos":.775,"color":"FFD23F"},"fade_out":.15},open("edit.json","w"),ensure_ascii=False,indent=1);print(len(S),"sfx")
