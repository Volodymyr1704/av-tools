#!/usr/bin/env python3
"""Английская озвучка тембром narrator2 БЕЗ русского акцента: произносит американский диктор (Kokoro), тембр накладывает Chatterbox VC.
say_n2.py script.json папка [--voice am_michael] [--ref голос.wav]   script: [{"t":"...","sp":1.0,"st":"N|W","gap":0.3}, ...] -> seg0.wav, seg1.wav ... (48 кГц стерео, −16 LUFS)
Около 4 с работы на 1 с речи. st=W — шёпот."""
import argparse, json, os, subprocess, sys, tempfile
H="/opt/av-ears"; D=os.path.dirname(os.path.abspath(__file__))
p=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("script"); p.add_argument("out"); p.add_argument("--voice",default="am_michael"); p.add_argument("--ref",default=f"{D}/voices/narrator2_en.wav"); p.add_argument("--tmp",help=argparse.SUPPRESS)
a=p.parse_args(); S=json.load(open(a.script)); os.makedirs(a.out,exist_ok=True)
if a.tmp:                                    # этап смены тембра, запускается в окружении tts
    import soundfile as sf, numpy as np, torch, librosa
    from chatterbox.vc import ChatterboxVC
    m=ChatterboxVC.from_pretrained("cpu"); sr0=24000; pad=np.zeros(int(sr0*.45)); part,acc,n=[],[],0
    for i in range(len(S)):
        w,sr=sf.read(f"{a.tmp}/seg{i}.wav"); w=w if sr==sr0 else librosa.resample(w,orig_sr=sr,target_sr=sr0)
        if n and n+len(w)>18*sr0: part.append(acc); acc,n=[],0
        acc.append((i,w)); n+=len(w)+len(pad)
    part.append(acc)
    for g in part:
        x=[pad]; pos=[]; c=len(pad)
        for i,w in g: pos.append((i,c,len(w))); x+=[w,pad]; c+=len(w)+len(pad)
        sf.write(f"{a.tmp}/g.wav",np.concatenate(x),sr0); torch.manual_seed(1)
        y=m.generate(f"{a.tmp}/g.wav",target_voice_path=a.ref).squeeze().numpy(); k=m.sr/sr0
        for i,c,l in pos:
            z=y[max(0,int((c-.06*sr0)*k)):int((c+l+.12*sr0)*k)].copy(); f=int(.02*m.sr); z[:f]*=np.linspace(0,1,f); z[-f:]*=np.linspace(1,0,f)
            sf.write(f"{a.tmp}/vc{i}.wav",z,m.sr); print("тембр: фраза",i,flush=True)
    sys.exit()
with tempfile.TemporaryDirectory() as t:
    json.dump([{"t":s["t"],"sp":s.get("sp",1.0),"v":a.voice} for s in S],open(f"{t}/s.json","w"))
    subprocess.run([sys.executable,f"{D}/say_en.py","--script",f"{t}/s.json",t],check=True,stdout=subprocess.DEVNULL)
    subprocess.run([f"{H}/tts/bin/python",__file__,a.script,a.out,"--ref",a.ref,"--tmp",t],check=True,stderr=subprocess.DEVNULL)
    for i,s in enumerate(S):
        src=f"{t}/vc{i}.wav"
        if s.get("st")=="W": subprocess.run([sys.executable,f"{D}/whisperize.py",src,f"{t}/w{i}.wav"],check=True,stdout=subprocess.DEVNULL); src=f"{t}/w{i}.wav"
        subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af","highpass=f=60,equalizer=f=150:t=q:w=0.8:g=1.5,loudnorm=I=-16:TP=-1.5:LRA=11,aresample=48000","-ac","2",f"{a.out}/seg{i}.wav"],check=True)
print("готово:",len(S),"фраз ->",a.out)
