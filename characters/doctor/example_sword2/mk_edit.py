import json
tm=json.load(open("timing.json"));T=tm["T"];K=tm["K"];TOT=tm["TOT"]
S=[]
def a(src,at,vol,**k): S.append({"src":"sfx/"+src,"at":round(max(0,at),3),"volume":vol,**k})
# хук: удар меча + хруст
a("sword_unsheathe_1.mp3",0.0,0.55,dur=0.6); a("wood_heavy_thud_1.mp3",0.25,0.7,dur=0.8); a("cinematic_boom_2.mp3",0.28,0.7); a("glitch_3.mp3",K["cm"],0.35)
a("heartbeat_2.mp3",K["aor"],0.5)
a("sword_unsheathe_1.mp3",K["rz"],0.45,dur=1.0); a("glitch_3.mp3",K["otk1"],0.3); a("wood_heavy_thud_1.mp3",K["ud"],0.7,dur=0.7); a("cinematic_boom_2.mp3",K["ud"],0.7)
# смены сцен
for st,_ in T[1:]: a("whoosh_1.mp3",st-0.35,0.25)
a("cinematic_boom_2.mp3",K["go"],0.55); a("beep.wav",K["go"]+0.05,0.3)
a("riser.wav",K["adr"]-0.2,0.25); a("glitch_3.mp3",K["plo"],0.3)
a("cinematic_boom_2.mp3",K["nel"],0.6); a("glitch_3.mp3",K["nel"],0.35)
a("metal_blade_slide_1.mp3",K["vyt"],0.5); a("cinematic_boom_2.mp3",K["hly"],0.5)
# сердцебиение ускоряется от сцены 4 до 8
t=T[5][0]; end=T[9][0]+T[9][1]
while t<end:
    p=(t-T[5][0])/(end-T[5][0]); bpm=90+60*p; a("heartbeat_2.mp3",t,0.22+0.25*p,dur=0.6); t+=60/bpm*2 if p<0.5 else 60/bpm*1.5
a("glitch_3.mp3",K["mozg"],0.25)
a("stream.wav",T[7][0],0.35,dur=T[7][1]); a("cinematic_boom_2.mp3",K["nel6"],0.5)
a("wood_heavy_thud_1.mp3",K["loz"],0.5,dur=0.8); a("paper_swoosh_3.mp3",K["leg"],0.3); a("cinematic_boom_2.mp3",K["ruk7"],0.35)
a("cinematic_boom_2.mp3",K["dvl"],0.45); a("riser.wav",K["tun"]-0.5,0.3); a("flatline.wav",K["gib"]-0.2,0.18,dur=1.2)
a("hooves.wav",K["kop"]-0.4,0.6,dur=3.0); a("cinematic_boom_2.mp3",K["nash"],0.45); a("glitch_3.mp3",K["umer"],0.3)
a("projector.wav",T[11][0],0.25,dur=1.0); a("cinematic_boom_2.mp3",K["y1403"],0.4); a("wood_heavy_thud_1.mp3",K["lico"],0.6,dur=0.6)
a("metal_blade_slide_1.mp3",K["shch"],0.35); a("cinematic_boom_2.mp3",K["vyzh"],0.45)
a("cinematic_boom_2.mp3",K["q"]-0.3,0.45)
E={"preset":"tiktok","clips":[{"src":"gfx.mp4","mute":True}],"voice":[{"src":"vo.wav","at":0}],
 "music":{"src":"music/dark_suspense_6.mp3","volume":0.4,"duck":True,"fade_in":0.2,"fade_out":1.5},
 "sfx":S,"captions":{"words":"words.json","style":"reels","pos":0.775,"color":"FFCF3A"},"fade_out":0.4}
json.dump(E,open("edit.json","w"),ensure_ascii=False,indent=1); print(len(S),"sfx")
