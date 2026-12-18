"""Находит моменты, куда просится звук: смены сцен/резкие появления. cues.py video.mp4 [--thr 0.25]"""
import sys, subprocess, re, argparse
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--thr", type=float, default=0.08); a = p.parse_args()
fps = eval(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","csv=p=0",a.f]).decode())
out = subprocess.run(["ffmpeg","-i",a.f,"-vf",f"select='gt(scene,{a.thr})',metadata=print","-an","-f","null","-"], capture_output=True, text=True).stderr
t = None
for line in out.splitlines():
    if m := re.search(r"pts_time:([\d.]+)", line): t = float(m.group(1))
    if (m := re.search(r"scene_score=([\d.]+)", line)) and t is not None:
        s = float(m.group(1)); kind = "whoosh/hit" if s > 0.15 else "pop/click"
        print(f"{t:7.2f}s  кадр {round(t*fps):5}  сила {s:.2f}  -> {kind}")
