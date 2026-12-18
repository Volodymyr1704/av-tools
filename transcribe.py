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
