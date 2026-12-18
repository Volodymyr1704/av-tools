"""Звук на профессиональный уровень: чистка голоса и громкость под соцсети (2 прохода loudnorm).
audio.py in.mp4 out.mp4 [--lufs -14] [--tp -1] [--voice] [--denoise 12] [--music-bed]
  --voice    : фильтр низа, de-ess-подобный срез, компрессор, «присутствие» голоса
  --denoise N: шумодав (дБ подавления, 6-20)"""
import argparse, json, subprocess
from avlib import probe, loudness
p = argparse.ArgumentParser(); p.add_argument("i"); p.add_argument("o")
p.add_argument("--lufs", type=float, default=-14); p.add_argument("--tp", type=float, default=-1.0); p.add_argument("--lra", type=float, default=11)
p.add_argument("--voice", action="store_true"); p.add_argument("--denoise", type=float, default=0)
a = p.parse_args()
pre = []
if a.denoise: pre.append(f"afftdn=nr={a.denoise}:nf=-50:tn=1")
if a.voice: pre += ["highpass=f=80", "lowpass=f=16000", "equalizer=f=250:t=q:w=1.2:g=-2", "equalizer=f=3500:t=q:w=1.0:g=2.5",
                    "equalizer=f=7500:t=q:w=2:g=-1.5", "acompressor=threshold=-20dB:ratio=3:attack=8:release=120:makeup=2"]
chain = ",".join(pre) if pre else "anull"
# проход 1: измеряем после обработки
r = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",a.i,"-vn","-af",f"{chain},loudnorm=I={a.lufs}:TP={a.tp}:LRA={a.lra}:print_format=json","-f","null","-"], capture_output=True, text=True).stderr
m = json.loads(r[r.rfind("{"):r.rfind("}")+1])
ln = (f"loudnorm=I={a.lufs}:TP={a.tp}:LRA={a.lra}:measured_I={m['input_i']}:measured_TP={m['input_tp']}:measured_LRA={m['input_lra']}"
      f":measured_thresh={m['input_thresh']}:offset={m['target_offset']}:linear=true")
af = f"{chain},{ln},aresample=48000"
info = probe(a.i)
vargs = ["-c:v","copy"] if info["has_video"] else ["-vn"]
subprocess.run(["ffmpeg","-v","error","-y","-i",a.i,"-af",af,*vargs,"-c:a","aac","-b:a","320k","-ar","48000","-movflags","+faststart",a.o], check=True)
l = loudness(a.o)
print(f"Было: {float(m['input_i']):.1f} LUFS, пик {float(m['input_tp']):.1f} dBTP  ->  Стало: {float(l['input_i']):.1f} LUFS, пик {float(l['input_tp']):.1f} dBTP  ({a.o})")
