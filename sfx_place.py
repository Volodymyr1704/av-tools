"""Звук в кадр: sfx_place.py in.mp4 out.mp4 a.mp3@1.25 b.wav@f37:0.6 (сек или кадр, :громкость)"""
import sys, subprocess, json
if len(sys.argv) < 4 or sys.argv[1] in ("-h", "--help"): raise SystemExit(__doc__)
inp, out, cues = sys.argv[1], sys.argv[2], sys.argv[3:]
fps = eval(json.loads(subprocess.check_output(["ffprobe","-v","error","-select_streams","v:0","-show_entries","stream=r_frame_rate","-of","json",inp]))["streams"][0]["r_frame_rate"])
has_audio = bool(subprocess.check_output(["ffprobe","-v","error","-select_streams","a","-show_entries","stream=index","-of","csv=p=0",inp]).strip())
args, filt, labels = ["ffmpeg","-y","-i",inp], [], []
for i, c in enumerate(cues, 1):
    f, t = c.rsplit("@", 1); vol = 1.0
    if ":" in t: t, vol = t.split(":"); vol = float(vol)
    sec = int(t[1:]) / fps if t.startswith("f") else float(t)
    args += ["-i", f]; ms = int(sec * 1000)
    filt.append(f"[{i}:a]aformat=sample_rates=44100:channel_layouts=stereo,volume={vol},adelay={ms}|{ms}[s{i}]"); labels.append(f"[s{i}]")
base = "[0:a]" if has_audio else ""
if not has_audio: filt.append("anullsrc=r=44100:cl=stereo[sil]"); base = "[sil]"
filt.append(f"{base}{''.join(labels)}amix=inputs={len(labels)+1}:duration=first:normalize=0[a]")
args += ["-filter_complex", ";".join(filt), "-map","0:v","-map","[a]","-c:v","copy","-c:a","aac","-b:a","192k","-shortest", out]
subprocess.run(args, check=True); print("ok ->", out)
