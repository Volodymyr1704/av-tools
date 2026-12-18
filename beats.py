"""Ритм музыки: темп, биты, сильные доли, акценты — для склеек в такт.
beats.py track.mp3 [--json beats.json] [--every 1|2|4]"""
import argparse, json, subprocess, numpy as np
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--json"); p.add_argument("--every", type=int, default=1, help="брать каждый N-й бит"); a = p.parse_args()
import librosa
raw = subprocess.check_output(["ffmpeg","-v","error","-i",a.f,"-ac","1","-ar","22050","-f","f32le","-"])
y = np.frombuffer(raw, np.float32).copy(); sr = 22050
tempo, bf = librosa.beat.beat_track(y=y, sr=sr, units="frames")
beats = librosa.frames_to_time(bf, sr=sr)
onset_env = librosa.onset.onset_strength(y=y, sr=sr)
strength = onset_env[bf] if len(bf) else np.array([])
# сильные доли: фаза из 4, где суммарная сила максимальна
phase = int(np.argmax([strength[i::4].sum() for i in range(4)])) if len(strength) >= 4 else 0
downbeats = beats[phase::4]
onsets = librosa.onset.onset_detect(onset_envelope=onset_env, sr=sr, units="time")
# акценты: самые сильные пики (дропы, удары)
peaks = onsets[np.argsort(onset_env[librosa.time_to_frames(onsets, sr=sr)])[::-1][:12]] if len(onsets) else []
rms = librosa.feature.rms(y=y)[0]; rt = librosa.frames_to_time(np.arange(len(rms)), sr=sr)
loud = rt[np.argmax(np.convolve(rms, np.ones(200)/200, "same"))]
res = {"tempo": round(float(np.atleast_1d(tempo)[0]), 1), "beats": [round(float(b),3) for b in beats[::a.every]],
       "downbeats": [round(float(b),3) for b in downbeats], "accents": sorted(round(float(x),3) for x in peaks), "loudest_part": round(float(loud),2)}
print(f"Темп: {res['tempo']} BPM, битов: {len(beats)}, сильных долей: {len(downbeats)}")
print("Сильные доли:", " ".join(f"{x:.2f}" for x in res["downbeats"][:32]), "..." if len(downbeats) > 32 else "")
print("Акценты:", " ".join(f"{x:.2f}" for x in res["accents"]))
print("Самая громкая часть около", res["loudest_part"], "с")
if a.json: json.dump(res, open(a.json, "w"), indent=1); print("->", a.json)
