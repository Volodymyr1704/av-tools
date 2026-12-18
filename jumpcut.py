"""Джамп-каты: вырезает паузы и тишину в речи.
jumpcut.py in.mp4 out.mp4 [--db -35] [--min 0.45] [--pad 0.12] [--dry]"""
import argparse, re, subprocess
from avlib import probe, PRESETS, color_tags
p = argparse.ArgumentParser(); p.add_argument("i"); p.add_argument("o")
p.add_argument("--db", type=float, default=-35, help="порог тишины, дБ"); p.add_argument("--min", type=float, default=0.45, help="мин. длина паузы, с")
p.add_argument("--pad", type=float, default=0.12, help="оставить запас вокруг речи, с"); p.add_argument("--dry", action="store_true"); p.add_argument("--crf", default="16")
a = p.parse_args()
info = probe(a.i); D = info["duration"]
err = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",a.i,"-vn","-af",f"silencedetect=n={a.db}dB:d={a.min}","-f","null","-"], capture_output=True, text=True).stderr
st = [float(x) for x in re.findall(r"silence_start: ([\d.]+)", err)]; en = [float(x) for x in re.findall(r"silence_end: ([\d.]+)", err)]
if len(en) < len(st): en.append(D)
keep, cur = [], 0.0
for s, e in zip(st, en):
    s2, e2 = s + a.pad, e - a.pad
    if e2 - s2 > 0.05:
        if s2 > cur: keep.append((cur, s2))
        cur = e2
if cur < D: keep.append((cur, D))
keep = [(max(0, s), min(D, e)) for s, e in keep if e - s > 0.08]
cut = D - sum(e - s for s, e in keep)
print(f"Пауз найдено: {len(st)}, вырезано {cut:.1f} с из {D:.1f} с, кусков: {len(keep)}")
for s, e in keep[:40]: print(f"  {s:7.2f} - {e:7.2f}")
if a.dry: raise SystemExit
expr = "+".join(f"between(t,{s:.3f},{e:.3f})" for s, e in keep)
open("/tmp/_jc_v.txt","w").write(f"select='{expr}',setpts=N/FRAME_RATE/TB")
open("/tmp/_jc_a.txt","w").write(f"aselect='{expr}',asetpts=N/SR/TB")
subprocess.run(["ffmpeg","-v","error","-y","-i",a.i,"-filter_script:v","/tmp/_jc_v.txt","-filter_script:a","/tmp/_jc_a.txt",
                "-c:v","libx264","-preset","slow","-crf",a.crf,"-pix_fmt","yuv420p",*color_tags(),"-c:a","aac","-b:a","320k","-movflags","+faststart",a.o], check=True)
print("->", a.o, f"{probe(a.o)['duration']:.2f} с")
