"""Раскадровка: лист кадров с таймкодами, чтобы «посмотреть» видео.
storyboard.py video [-o sheet.jpg] [--every 2] [--cols 6] [--width 240] [--scenes] [--start 0 --end 30]"""
import signal; signal.signal(signal.SIGPIPE, signal.SIG_DFL)
import argparse, os, subprocess, tempfile, re
from avlib import probe, find_font
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("-o", default="storyboard.jpg")
p.add_argument("--every", type=float); p.add_argument("--n", type=int, default=24); p.add_argument("--cols", type=int, default=6)
p.add_argument("--width", type=int, default=240); p.add_argument("--scenes", action="store_true", help="кадры на сменах сцен")
p.add_argument("--start", type=float, default=0); p.add_argument("--end", type=float)
a = p.parse_args()
info = probe(a.f); end = a.end or info["duration"]; dur = max(end - a.start, 0.01)
font = find_font("Inter", "Bold") or ""
times = []
if a.scenes:
    out = subprocess.run(["ffmpeg","-ss",str(a.start),"-to",str(end),"-i",a.f,"-vf","select='gt(scene,0.08)',metadata=print","-an","-f","null","-"], capture_output=True, text=True).stderr
    times = [a.start] + [a.start + float(x) for x in re.findall(r"pts_time:([\d.]+)", out)]
else:
    step = a.every or dur / a.n
    t = a.start + step / 2
    while t < end: times.append(t); t += step
times = times[:120]
tmp = tempfile.mkdtemp()
for k, t in enumerate(times):
    label = f"{int(t//60)}\\:{t%60:05.2f}"
    vf = f"scale={a.width}:-2,drawtext=fontfile={font}:text='{label}':x=6:y=h-th-6:fontsize={max(12,a.width//14)}:fontcolor=white:box=1:boxcolor=black@0.6:boxborderw=4"
    subprocess.run(["ffmpeg","-v","error","-ss",f"{t:.3f}","-i",a.f,"-frames:v","1","-vf",vf,"-y",f"{tmp}/{k:04}.png"], check=True)
rows = (len(times) + a.cols - 1) // a.cols
subprocess.run(["ffmpeg","-v","error","-y","-framerate","1","-i",f"{tmp}/%04d.png","-vf",f"tile={a.cols}x{rows}:padding=4:margin=4:color=0x202020","-frames:v","1","-q:v","3",a.o], check=True)
print(f"{a.o}: {len(times)} кадров, {a.cols}x{rows}")
for k, t in enumerate(times): print(f"  #{k+1:<3} {t:7.2f}s")
