#!/usr/bin/env python3
"""ВСЕ УШИ СРАЗУ: старые (Praat, Whisper, PANNs, LUFS) + новые (Audiobox, акцент).
ears.py файл [--text script.json|текст.txt] [--lang ru|en] [--sounds] [--model medium]
Печатает: общий замер, потерянные слова (сравнение со сценарием) и таблицу по фразам с пометками, что переделать.
--sounds — ещё и список звуков в миксе (для готового ролика). Пометки — повод переслушать, а не приговор: последнее слово за человеком."""
import argparse, difflib, fcntl, json, os, re, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np, parselmouth
H = os.path.dirname(os.path.realpath(__file__))
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("f"); p.add_argument("--text"); p.add_argument("--lang", default="ru"); p.add_argument("--sounds", action="store_true"); p.add_argument("--model", default="medium")
a = p.parse_args(); lock = open('/tmp/av-ears.lock', 'w'); fcntl.flock(lock, fcntl.LOCK_EX)  # по одной проверке за раз
T2 = {**os.environ, 'OMP_NUM_THREADS': '2', 'MKL_NUM_THREADS': '2', 'OMP_WAIT_POLICY': 'PASSIVE'}; SR = 24000; d = tempfile.mkdtemp(prefix="ears_")
x = np.frombuffer(subprocess.check_output(["ffmpeg", "-v", "error", "-i", a.f, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"]), np.float32).astype(np.float64)
db = lambda v: 20 * np.log10(np.sqrt(np.mean(v ** 2)) + 1e-9) if len(v) else -90.0
# фразы по паузам: порог относительно громкости речи
h = SR // 100; e = np.array([db(x[i:i + h]) for i in range(0, len(x) - h, h)]); on = e > np.percentile(e, 90) - 32
ph, s, q = [], None, 0
for i, v in enumerate(np.append(on, [False] * 40)):
    if v: s = i if s is None else s; q = 0
    elif s is not None:
        q += 1
        if q >= 30:
            if i - q - s > 25: ph.append((s / 100, (i - q + 1) / 100))
            s = None
def sh(*c): r = subprocess.run([sys.executable, *c], capture_output=True, text=True, env=T2); return r.stdout if r.returncode == 0 else "ОШИБКА " + r.stderr[-300:]
fs = []
for i, (b, c) in enumerate(ph):
    f = f"{d}/p{i:03}.wav"; subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", str(max(0, b - .05)), "-to", str(c + .05), "-i", a.f, "-vn", "-ac", "1", f], check=True); fs.append(f)
W = f"{d}/w.json"
with ThreadPoolExecutor(2) as ex:
    T = ex.submit(sh, f"{H}/transcribe.py", a.f, "--lang", a.lang, "--model", a.model, "--json", W)
    J = ex.submit(sh, f"{H}/voice_judge.py", a.f, *fs); old = sh(f"{H}/voice_check.py", a.f)
    tr, jd = T.result(), J.result()
words = [(w["s"], w["e"], w["w"].strip()) for w in json.load(open(W))["words"]] if os.path.exists(W) else []
# распознаватель теряет шёпот рядом с паузами: фразы без слов слушаем ещё раз отдельно
for i, (b, c) in enumerate(ph):
    if c - b > .5 and not any(b - .15 <= (w[0] + w[1]) / 2 <= c + .15 for w in words):
        O = f"{d}/o{i}.json"; sh(f"{H}/transcribe.py", fs[i], "--lang", a.lang, "--model", a.model, "--json", O)
        if os.path.exists(O): words += [(w["s"] + b - .05, w["e"] + b - .05, w["w"].strip()) for w in json.load(open(O))["words"]]
words.sort()
L = jd.splitlines(); full = next((l for l in L[1:] if l.startswith(os.path.basename(a.f)[:27])), ""); pq = {m[1]: float(m[2]) for l in L if (m := re.match(r"(p\d{3})\.wav\s+([\d.]+)", l))}
l = subprocess.run(["ffmpeg", "-hide_banner", "-i", a.f, "-vn", "-af", "loudnorm=print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; l = json.loads(l[l.rindex("{"):])
print(f"ФАЙЛ {os.path.basename(a.f)}  {len(x) / SR:.1f} с  |  {l['input_i']} LUFS, пик {l['input_tp']} dBTP")
print("СТАРЫЕ УШИ\n" + old.rstrip() + "\nНОВЫЕ УШИ\n" + (L[0] + "\n" + full if full else jd))
R = []
for i, (b, c) in enumerate(ph):
    v = x[int(b * SR):int(c * SR)]; f0 = parselmouth.Sound(v, SR).to_pitch(.01, 60, 350).selected_array["frequency"]; vo = (f0 > 0).mean(); f0 = f0[f0 > 0]
    ws = [w for w in words if b - .15 <= (w[0] + w[1]) / 2 <= c + .15]
    R.append(dict(b=b, c=c, db=db(v), it=np.std(12 * np.log2(f0 / np.median(f0))) if len(f0) > 15 else 0, vo=vo, wh=vo < .45, t=sum(len(re.findall("[аеёиоуыэюяaeiouy]+" if a.lang == "en" else "[аеёиоуыэюя]", w[2].lower())) for w in ws) / max(.2, c - b), q=pq.get(f"p{i:03}", 0), tx=" ".join(w[2] for w in ws)))
if R:
    Q = np.median([r["q"] for r in R]); D = np.median([r["db"] for r in R if not r["wh"]] or [r["db"] for r in R])
    print("\nПО ФРАЗАМ   (инт. — размах интонации в полутонах, темп — слогов/с)\n     время   инт.  темп    дБ  кач.  фраза")
    for r in R:
        n = []
        if not r["wh"] and r["it"] < 1.5 and r["c"] - r["b"] > 1: n.append("монотонно")
        if r["db"] < D - (12 if r["wh"] else 7): n.append("тихо")
        if r["q"] and r["q"] < Q - .8 and not r["wh"] and r["c"] - r["b"] >= 2: n.append("звук хуже остальных")
        if not r["tx"]: n.append("слов не разобрать")
        print(f"{r['b']:6.1f}-{r['c']:5.1f} {'шёпот' if r['wh'] else format(r['it'], '5.1f')} {r['t']:5.1f} {r['db']:5.0f} {r['q']:5.1f}  {r['tx'][:60]}" + ("   ⚠️ " + ", ".join(n) if n else ""))
    N = [r["t"] for r in R if r["t"]]; g = [R[i + 1]["b"] - R[i]["c"] for i in range(len(R) - 1)]
    print(f"\nПОДАЧА: темп от {min(N, default=0):.1f} до {max(N, default=0):.1f} слогов/с, шёпотом {sum(r['wh'] for r in R)} из {len(R)}, пауз длиннее 1 с: {sum(v > 1 for v in g)}")
if a.text:
    raw = open(a.text).read(); raw = " ".join(s["t"] for s in json.loads(raw)) if a.text.endswith(".json") else raw
    nz = lambda s: [w for w in re.findall(r"[а-яa-z0-9']+", s.lower().replace("ё", "е"))]
    A, B = nz(raw), nz(" ".join(w[2] for w in words)); bad = [(" ".join(A[i:j]), " ".join(B[k:m])) for o, i, j, k, m in difflib.SequenceMatcher(None, A, B, False).get_opcodes() if o != "equal"]
    NUM = re.compile(r"ноль|од[ие]н|одна|два|две|три|четыре|пять|шесть|семь|восемь|девять|десять|\w+дцать|сорок|\w+десят|девяносто|сто|двести|тысяч\w*|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twelve|\w+teen|\w+ty|hundred|thousand|and")
    nums = [b for b in bad if re.fullmatch(r"[\d ]+", b[1]) and b[0] and all(NUM.fullmatch(t) for t in b[0].split())]; bad = [b for b in bad if b not in nums]
    print("\nСЦЕНАРИЙ ↔ УСЛЫШАНО: " + ("всё совпало" if not bad else "") + "".join(f"\n  «{u or '—'}» → «{v or 'ПРОПАЛО'}»" for u, v in bad) + (f"\n  (числа цифрами, проверить глазами: {', '.join(u + '=' + v for u, v in nums)})" if nums else ""))
if a.sounds: print("\nЗВУКИ\n" + sh(f"{H}/listen.py", a.f, "--step", "2"))
