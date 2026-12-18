"""Субтитры как в Reels/TikTok: по 1-3 слова, активное слово подсвечено, «поп»-анимация.
captions.py video out.mp4 [--words words.json | --model medium --lang ru] [--style reels|clean|box|karaoke]
           [--color FFD400] [--font "Montserrat"] [--size 0] [--pos 0.72] [--max-words 3] [--upper] [--ass-only subs.ass]
Правка текста: сделайте words.json через transcribe.py, поправьте слова, передайте --words."""
import argparse, json, os, subprocess, re
from avlib import probe, ts_ass, find_font, color_tags
p = argparse.ArgumentParser(); p.add_argument("i"); p.add_argument("o", nargs="?")
p.add_argument("--words"); p.add_argument("--model", default="medium"); p.add_argument("--lang"); p.add_argument("--prompt")
p.add_argument("--style", default="reels", choices=["reels","clean","box","karaoke"]); p.add_argument("--color", default="FFD400")
p.add_argument("--font", default="Montserrat"); p.add_argument("--weight", default="Black"); p.add_argument("--size", type=int, default=0)
p.add_argument("--pos", type=float, default=0.70, help="высота центра субтитров, доля кадра"); p.add_argument("--max-words", type=int, default=3)
p.add_argument("--max-chars", type=int, default=18); p.add_argument("--upper", action="store_true"); p.add_argument("--ass-only"); p.add_argument("--crf", default="16")
a = p.parse_args()
if a.upper and a.max_chars == 18: a.max_chars = 14
info = probe(a.i); W, H = info["width"], info["height"]
if a.words: words = json.load(open(a.words))["words"]
else:
    import whisper
    r = whisper.load_model(a.model, device="cpu").transcribe(a.i, language=a.lang, word_timestamps=True, fp16=False, initial_prompt=a.prompt, condition_on_previous_text=False)
    words = [{"w": w["word"].strip(), "s": w["start"], "e": w["end"]} for s in r["segments"] for w in s.get("words", [])]
    json.dump({"words": words}, open(os.path.splitext(a.o or a.i)[0] + ".words.json", "w"), ensure_ascii=False, indent=1)
words = [w for w in words if w["w"]]
# группировка в фразы: по числу слов, длине, паузам и знакам препинания
groups, cur = [], []
for k, w in enumerate(words):
    cur.append(w); txt = " ".join(x["w"] for x in cur)
    nxt = words[k+1] if k+1 < len(words) else None
    gap = (nxt["s"] - w["e"]) if nxt else 9
    if len(cur) >= a.max_words or len(txt) >= a.max_chars or gap > 0.35 or re.search(r"[.!?,:;—]$", w["w"]) or not nxt:
        groups.append(cur); cur = []
def esc(t): return t.replace("{", "(").replace("}", ")")
def hexbgr(h): h = h.lstrip("#"); return f"&H00{h[4:6]}{h[2:4]}{h[0:2]}&"
size = a.size or int(min(W, H) * (0.085 if a.style in ("reels","box") else 0.06))
y = int(H * a.pos); hl = hexbgr(a.color)
outline, shadow, bord = (max(3, size//9), 2, 1) if a.style != "box" else (max(8, size//5), 0, 3)
back = "&H00000000&" if a.style != "box" else "&H40000000&"
font_name = a.font if find_font(a.font, a.weight) else "Inter"
hdr = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {W}
PlayResY: {H}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,{font_name} {a.weight},{size},&H00FFFFFF&,{hl},&H00000000&,{back},-1,0,0,0,100,100,0,0,{bord},{outline},{shadow},5,{int(W*0.06)},{int(W*0.06)},0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
ev = []
pos = f"\\an5\\pos({W//2},{y})"
cw = 0.66 if a.upper else 0.56   # средняя ширина символа в долях кегля (Black)
for g in groups:
    gs, ge = g[0]["s"], g[-1]["e"]
    L = len(" ".join(w["w"] for w in g)); maxw = W * 0.86
    fs = int(min(size, maxw / max(1, L * cw)))
    pos = f"\\an5\\pos({W//2},{y})" + (f"\\fs{max(fs, int(size*0.62))}" if fs < size else "")
    ge = max(ge, gs + 0.3)
    T = lambda w: esc(w["w"].upper() if a.upper else w["w"])
    if a.style == "clean":
        ev.append(f"Dialogue: 0,{ts_ass(gs)},{ts_ass(ge)},Main,,0,0,0,,{{{pos}\\fad(80,60)}}" + " ".join(T(w) for w in g)); continue
    if a.style == "karaoke":
        parts = "".join(f"{{\\kf{max(1,int((w['e']-w['s'])*100))}}}{T(w)} " for w in g)
        ev.append(f"Dialogue: 0,{ts_ass(gs)},{ts_ass(ge)},Main,,0,0,0,,{{{pos}}}{parts.strip()}"); continue
    for j, w in enumerate(g):
        s = w["s"] if j else gs; e = g[j+1]["s"] if j+1 < len(g) else ge
        if e <= s: continue
        txt = " ".join((f"{{\\c{hl}}}{T(x)}{{\\c&H00FFFFFF&}}" if x is w else T(x)) for x in g)
        pop = "\\fscx92\\fscy92\\t(0,90,\\fscx100\\fscy100)" if j == 0 else ""
        ev.append(f"Dialogue: 0,{ts_ass(s)},{ts_ass(e)},Main,,0,0,0,,{{{pos}{pop}}}{txt}")
ass = a.ass_only or os.path.splitext(a.o)[0] + ".ass"
open(ass, "w").write(hdr + "\n".join(ev) + "\n")
print(f"Фраз: {len(groups)}, слов: {len(words)} -> {ass}")
if a.ass_only: raise SystemExit
vf = f"subtitles=filename='{ass}':fontsdir=/usr/share/fonts"
subprocess.run(["ffmpeg","-v","error","-y","-i",a.i,"-vf",vf,"-c:v","libx264","-preset","slow","-crf",a.crf,"-pix_fmt","yuv420p",*color_tags(),
                "-c:a","copy","-movflags","+faststart",a.o], check=True)
print("->", a.o)
