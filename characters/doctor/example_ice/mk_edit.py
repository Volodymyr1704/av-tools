import json, subprocess
tm=json.load(open("timing.json"));T=tm["T"];K=tm["K"];TOT=tm["TOT"]
S=[]
def a(src,at,vol,**k): S.append({"src":"sfx/"+src,"at":round(max(0,at),3),"volume":vol,**k})
e=lambda k:T[k][0]+T[k][1]
# S0 хук: всплеск, пузыри, судорожный вдох, гул под водой
a("splash_into_water_1.mp3",0,0.7,dur=1.6); a("underwater_bubbles_1.mp3",0.1,0.6); a("gasp_breath_1.mp3",K["vdoh"]-0.35,0.8,dur=1.4); a("underwater_ambience_1.mp3",0,0.5,dur=T[1][0]+0.2)
# S1 шаги по снегу → треск → всплеск
for k in range(3): a("footsteps_snow_1.mp3",T[1][0]+k*0.45,0.5,dur=0.45)
a("ice_cracking_1.mp3",K["prov"]-0.35,0.9); a("splash_into_water_1.mp3",K["prov"]+0.15,0.8,dur=2.0); a("underwater_bubbles_1.mp3",K["prov"]+0.5,0.5); a("gasp_breath_1.mp3",K["vdoh1"]-0.35,0.6,dur=1.2)
# S2 правило 1-10-1: ветер, щелчки карточек
a("winter_wind_1.mp3",T[2][0],0.35,dur=T[2][1]+0.4)
for k in ("odin","des","odin6"): a("beep.wav",K[k],0.35)
a("cinematic_boom_2.mp3",K["uton"],0.55)
# S3 тяжёлое дыхание, барахтанье
a("heavy_breathing_cold_1.mp3",T[3][0],0.45,dur=T[3][1]); a("splash_into_water_1.mp3",K["bit"]-0.1,0.45,dur=1.5); a("underwater_bubbles_1.mp3",K["zahl"],0.6); a("glitch_3.mp3",K["zahl"],0.3)
# S4 стук зубов, скрежет по льду
t=T[4][0]
while t<e(4)-0.3: a("teeth_chattering_1.mp3",t,0.45); t+=0.5
a("paper_swoosh_3.mp3",K["grud"],0.4); a("paper_swoosh_3.mp3",K["polzi"],0.4); a("paper_swoosh_3.mp3",K["polzi"]+0.9,0.35)
# S5 шёпот: тишина, сердце, тихий треск
a("heartbeat_2.mp3",T[5][0],0.45); a("ice_cracking_1.mp3",K["prol"],0.55)
# S6 ветер, сердце замедляется
a("winter_wind_1.mp3",T[6][0],0.3,dur=T[6][1]); a("heartbeat_2.mp3",K["soz"],0.45); a("heartbeat_2.mp3",K["soz"]+1.4,0.35)
# S7 доктор: пульс
t=T[7][0]
while t<e(7)-0.4: a("heartbeat_2.mp3",t,0.25,dur=0.6); t+=1.1
a("glitch_3.mp3",K["palc"],0.25)
# S8-9 бег по снегу
a("snow_crunch_running_1.mp3",K["drug"]-0.1,0.6,dur=e(9)-K["drug"]+0.3)
# S10 медленные шаги по льду → треск → тишина
crack=K["poln"]+1.6
t=T[10][0]
while t<crack-0.2: a("footsteps_snow_1.mp3",t,0.55,dur=0.45); t+=0.6
a("ice_cracking_1.mp3",K["poln"]+0.2,0.4); a("ice_cracking_1.mp3",crack-0.05,1.0); a("cinematic_boom_2.mp3",crack,0.8); a("splash_into_water_1.mp3",crack+0.05,0.9,dur=2.5); a("underwater_bubbles_1.mp3",crack+0.6,0.5)
# S11 больница: монитор
t=T[11][0]
while t<e(11): a("hospital_monitor_beep_1.mp3",t,0.3,dur=1.0); t+=1.0
# S14 факт, S15 выбор
a("whoosh_1.mp3",T[14][0]-0.35,0.3); a("cinematic_boom_2.mp3",K["kanad"],0.4)
a("beep.wav",K["odin15"],0.4); a("beep.wav",K["dva"],0.4); a("cinematic_boom_2.mp3",K["chto"],0.5)
for k in (1,2,3,4,6,8,11,15): a("whoosh_1.mp3",T[k][0]-0.3,0.2)
# музыка: затихает в паузе после треска и на «нормально всё»
mute=[(crack-0.1,T[11][0]+0.3,0.0),(T[12][0],e(13)+0.4,0.35)]
expr="*".join(f"if(between(t,{a0:.2f},{b0:.2f}),{g},1)" for a0,b0,g in mute)
subprocess.run(["ffmpeg","-v","error","-y","-stream_loop","-1","-i","music/dark_suspense_6.mp3","-t",str(TOT),"-af",f"volume='{expr}':eval=frame","-ar","48000","-ac","2","music/bed.wav"],check=True)
E={"preset":"tiktok","clips":[{"src":"gfx.mp4","mute":True}],"voice":[{"src":"vo.wav","at":0}],
 "music":{"src":"music/bed.wav","volume":0.38,"duck":True,"fade_in":0.2,"fade_out":1.5},
 "sfx":S,"captions":{"words":"words.json","style":"reels","pos":0.775,"color":"7FD8FF"},"fade_out":0.4}
json.dump(E,open("edit.json","w"),ensure_ascii=False,indent=1); print(len(S),"sfx")
