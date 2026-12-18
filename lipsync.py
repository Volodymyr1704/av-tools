#!/usr/bin/env python3
"""lipsync.py voice.wav env.json [--fps 30] — огибающая голоса по кадрам (0..1) для анимации рта персонажа.
Пишет JSON-массив: одно число на кадр. В сцене: Doctor.update(t,{v:V[Math.floor(t*30)]})."""
import argparse, json, subprocess, numpy as np
ap = argparse.ArgumentParser(); ap.add_argument("wav"); ap.add_argument("out"); ap.add_argument("--fps", type=float, default=30)
a = ap.parse_args()
sr = 16000
raw = subprocess.run(["ffmpeg","-v","error","-i",a.wav,"-ac","1","-ar",str(sr),"-f","f32le","-"], capture_output=True, check=True).stdout
x = np.frombuffer(raw, np.float32)
hop = sr/a.fps; n = int(len(x)/hop)+1
rms = np.array([np.sqrt(np.mean(x[int(i*hop):int((i+1)*hop)]**2)+1e-12) for i in range(n)])
db = 20*np.log10(rms+1e-9); ref = np.percentile(db[db>-60], 95) if (db>-60).any() else -20
v = np.clip((db-(ref-30))/30, 0, 1)
for i in range(1, n): v[i] = max(v[i], v[i-1]*0.6)   # плавное закрытие рта
v = np.round(v, 3).tolist()
json.dump(v, open(a.out, "w"))
print(f"lipsync: {n} кадров @ {a.fps} fps -> {a.out}")
