import json, sys, torch, soundfile as sf, subprocess
from omnivoice import OmniVoice, VoiceClonePrompt
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
P={}
S=json.load(open("script.json")); IDX=[int(x) for x in sys.argv[1:]]
for i,s in enumerate(S):
    if IDX and i not in IDX: continue
    v=s.get("v","narrator2"); P.setdefault(v,VoiceClonePrompt.load(f"/opt/av-tools/voices/{v}.pt"))
    a=m.generate(text=s["t"],voice_clone_prompt=P[v],num_step=32,speed=s["sp"])[0]
    sf.write(f"raw{i}.wav",a,24000)
    src=f"raw{i}.wav"
    if s["st"]=="W": subprocess.run(["python3","whisper.py",src,f"wh{i}.wav"],check=True); src=f"wh{i}.wav"
    subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af","highpass=f=60,deesser=i=0.3:f=0.5,equalizer=f=150:t=q:w=0.8:g=1.5,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000","-ac","2",f"seg{i}.wav"],check=True)
    print("seg",i,round(len(a)/24000,2),flush=True)
