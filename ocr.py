"""Читает текст в кадре (надписи, титры, интерфейсы) с таймкодами.
ocr.py video [--every 1.0] [--lang rus+ukr+eng] [--crop x,y,w,h (доли 0-1)]"""
import argparse, subprocess, tempfile, os, glob, difflib
import pytesseract, cv2
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--every", type=float, default=1.0); p.add_argument("--lang", default="rus+ukr+eng")
p.add_argument("--crop"); p.add_argument("--min-conf", type=int, default=75); a = p.parse_args()
tmp = tempfile.mkdtemp()
vf = f"fps=1/{a.every}"
if a.crop: x, y, w, h = map(float, a.crop.split(",")); vf += f",crop=iw*{w}:ih*{h}:iw*{x}:ih*{y}"
subprocess.run(["ffmpeg","-v","error","-i",a.f,"-vf",vf+",scale='max(iw,1600)':-2:flags=lanczos","-q:v","2",f"{tmp}/%05d.jpg"], check=True)
prev, start = "", 0
def flush(t):
    if prev: print(f"[{start:6.1f}-{t:6.1f}] {prev}")
files = sorted(glob.glob(f"{tmp}/*.jpg"))
for k, fn in enumerate(files):
    t = k * a.every
    img = cv2.imread(fn); g = cv2.cvtColor(img, cv2.COLOR_BGR2GRAY)
    texts = []
    for im in (g, 255 - g):  # светлый и тёмный текст
        d = pytesseract.image_to_data(im, lang=a.lang, config="--psm 11", output_type=pytesseract.Output.DICT)
        texts.append([w for w, c in zip(d["text"], d["conf"]) if w.strip() and float(c) >= a.min_conf and len(w.strip()) > 1 and any(ch.isalnum() for ch in w)])
    words = max(texts, key=len)
    txt = " ".join(words)
    if difflib.SequenceMatcher(None, txt, prev).ratio() < 0.7:
        flush(t); prev, start = txt, t
flush(len(files) * a.every)
