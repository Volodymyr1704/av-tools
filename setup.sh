#!/bin/bash
pip install -q panns-inference librosa openai-whisper
mkdir -p /opt/av-tools ~/.claude
cat > /opt/av-tools/sfx_find.py <<'EOF'
"""Openverse: sfx_find.py "whoosh" [-n 10] [--get N]"""
import sys, json, os, urllib.request, urllib.parse, argparse
p = argparse.ArgumentParser(); p.add_argument("q"); p.add_argument("--get", type=int); p.add_argument("-n", type=int, default=10)
p.add_argument("--max-sec", type=float, default=15)
a = p.parse_args()
url = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode({"q": a.q, "page_size": 40})
req = urllib.request.Request(url, headers={"User-Agent": "sfx-tool/1.0"})
res = json.load(urllib.request.urlopen(req, timeout=30))["results"]
res = [r for r in res if (r.get("duration") or 0) / 1000 <= a.max_sec][: a.n]
for i, r in enumerate(res, 1):
    print(f"{i:2}. {r['title'][:50]:50} {(r.get('duration') or 0)/1000:5.1f}s  {r.get('license')}  {r.get('source')}")
if a.get:
    r = res[a.get - 1]; os.makedirs("sfx", exist_ok=True)
    ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1] or ".mp3"
    out = f"sfx/{a.q.replace(' ','_')}_{a.get}{ext}"
    urllib.request.urlretrieve(r["url"], out)
    print("saved", out, "| автор:", r.get("creator"), "| лицензия:", r.get("license"), r.get("foreign_landing_url"))
EOF
cat > /opt/av-tools/sfx_place.py <<'EOF'
"""Звук в кадр: sfx_place.py in.mp4 out.mp4 a.mp3@1.25 b.wav@f37:0.6 (сек или кадр, :громкость)"""
import sys, subprocess, json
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
EOF
cat > /opt/av-tools/cues.py <<'EOF'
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
EOF
cat > /opt/av-tools/listen.py <<'EOF'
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
EOF
cat > /opt/av-tools/transcribe.py <<'EOF'
"""Расшифровка речи с таймкодами (Whisper). transcribe.py video.mp4 [--model small] [--srt out.srt]"""
import argparse, whisper
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--model", default="small"); p.add_argument("--srt"); p.add_argument("--lang")
a = p.parse_args()
r = whisper.load_model(a.model, device="cpu").transcribe(a.f, language=a.lang, word_timestamps=True, fp16=False)
ts = lambda s: f"{int(s//3600):02}:{int(s%3600//60):02}:{int(s%60):02},{int(s*1000%1000):03}"
for s in r["segments"]: print(f"[{s['start']:6.2f}-{s['end']:6.2f}] {s['text'].strip()}")
if a.srt:
    with open(a.srt, "w") as f:
        for i, s in enumerate(r["segments"], 1): f.write(f"{i}\n{ts(s['start'])} --> {ts(s['end'])}\n{s['text'].strip()}\n\n")
EOF
cat > ~/.claude/CLAUDE.md <<'EOF'
# Аудио-инструменты для видео: python3 /opt/av-tools/<скрипт> -h
- sfx_find.py: поиск/скачивание звуков в Openverse (без ключа)
- cues.py: моменты, куда просится звук (таймкод+кадр)
- sfx_place.py: звук точно в кадр
- listen.py: PANNs, что звучит по времени (527 классов)
- transcribe.py: Whisper, речь с таймкодами и .srt
EOF
