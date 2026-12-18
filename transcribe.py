"""Расшифровка речи (Whisper) с таймингом каждого слова.
transcribe.py video [--model small|medium|large-v3] [--lang ru] [--srt out.srt] [--json words.json]
Совет: для финальных субтитров берите --model medium (точнее, но медленнее)."""
import argparse, json, whisper
from avlib import ts_srt
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--model", default="small"); p.add_argument("--srt"); p.add_argument("--json"); p.add_argument("--lang")
p.add_argument("--prompt", help="подсказка: имена, термины (напр. 'Claude, Openverse, PANNs')")
a = p.parse_args()
r = whisper.load_model(a.model, device="cpu").transcribe(a.f, language=a.lang, word_timestamps=True, fp16=False, initial_prompt=a.prompt, condition_on_previous_text=False)
for s in r["segments"]: print(f"[{s['start']:6.2f}-{s['end']:6.2f}] {s['text'].strip()}")
if a.srt:
    with open(a.srt, "w") as f:
        for i, s in enumerate(r["segments"], 1): f.write(f"{i}\n{ts_srt(s['start'])} --> {ts_srt(s['end'])}\n{s['text'].strip()}\n\n")
if a.json:
    words = [{"w": w["word"].strip(), "s": round(w["start"], 3), "e": round(w["end"], 3)} for s in r["segments"] for w in s.get("words", [])]
    json.dump({"language": r.get("language"), "text": r["text"], "segments": [{"s": s["start"], "e": s["end"], "t": s["text"].strip()} for s in r["segments"]], "words": words},
              open(a.json, "w"), ensure_ascii=False, indent=1)
    print("->", a.json, f"({len(words)} слов)")
