import json, torch, soundfile as sf, subprocess
from omnivoice import OmniVoice, VoiceClonePrompt
m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cpu", dtype=torch.float32)
p = VoiceClonePrompt.load("/opt/av-tools/voices/deep.pt")
import sys
IDX=[int(x) for x in sys.argv[1:]]
for i, t in enumerate(json.load(open("script.json"))):
    if IDX and i not in IDX: continue
    a = m.generate(text=t, voice_clone_prompt=p, num_step=32)[0]
    sf.write(f"raw{i}.wav", a, 24000)
    subprocess.run(["ffmpeg","-v","error","-y","-i",f"raw{i}.wav","-af","highpass=f=60,deesser=i=0.3:f=0.5,equalizer=f=150:t=q:w=0.8:g=1.5,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000","-ac","2",f"seg{i}.wav"], check=True)
    print("seg", i, round(len(a)/24000, 2), flush=True)
