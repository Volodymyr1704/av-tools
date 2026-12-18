"""PANNs: listen.py video [--step 1.0] [--top 3]"""
import sys, subprocess, argparse, numpy as np
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--step", type=float, default=1.0); p.add_argument("--top", type=int, default=3); p.add_argument("--min", type=float, default=0.15)
a = p.parse_args()
raw = subprocess.check_output(["ffmpeg","-v","error","-i",a.f,"-ac","1","-ar","32000","-f","f32le","-"])
wav = np.frombuffer(raw, np.float32)
import torch; _l = torch.load; torch.load = lambda *x, **k: _l(*x, **{**k, "weights_only": False})
from panns_inference import SoundEventDetection, AudioTagging, labels
at = AudioTagging(checkpoint_path=None, device="cpu")
clip, _ = at.inference(wav[None, :])
print("== Весь файл ==")
for i in np.argsort(clip[0])[::-1][:10]: print(f"  {labels[i]:30} {clip[0][i]:.2f}")
sed = SoundEventDetection(checkpoint_path=None, device="cpu")
fw = sed.inference(wav[None, :])[0]          # (frames, 527), 100 кадров/сек
hop = int(a.step * 100)
print(f"\n== Таймлайн (шаг {a.step}s) ==")
for s in range(0, fw.shape[0], hop):
    m = fw[s:s+hop].max(0); top = [i for i in np.argsort(m)[::-1][:a.top] if m[i] >= a.min]
    print(f"{s/100:6.1f}s  " + ", ".join(f"{labels[i]} {m[i]:.2f}" for i in top))
