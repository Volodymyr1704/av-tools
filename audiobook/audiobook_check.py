#!/usr/bin/env python3
"""Проверка звучания аудиокниг. Один файл, Windows / macOS / Linux, ffmpeg не нужен.
Установка:  pip install -r requirements.txt
Запуск:     python audiobook_check.py книга.mp3 [ещё.mp3 | папка] [--text книга.txt] [--lang ru] [--model small] [--minutes 10] [--no-words] [--full] [--out отчёты]
Из бота:    from audiobook_check import check;  r = check("глава1.mp3", text="глава1.txt");  r["verdict"], r["problems"]
Ищет: хрип, монотонность, фоновый шум, перегруз, щелчки, провалы тишины, скачки громкости, темп, неразборчивые места,
повторы (нейросеть «зациклилась»), пропущенный и лишний текст (если дан --text).
--full включает все уши: качество и приятность звука из 10 (Audiobox) и посторонние звуки (PANNs). Нужно pip install -r requirements-full.txt и ~1,5 ГБ моделей.
Рядом пишет <имя>.report.md (для человека) и <имя>.report.json (для бота). Аудио не меняет.
Код выхода: 0 — хорошо, 1 — послушать отмеченные места, 2 — брак, 3 — файл не проверен.
Неправильные ударения и актёрскую игру НЕ оценивает: это только на слух. Пометки — повод переслушать, а не приговор."""
import argparse, difflib, json, os, re, sys
from pathlib import Path
import av, numpy as np, parselmouth
from scipy import signal as ss

EXT = {".mp3", ".m4a", ".m4b", ".wav", ".ogg", ".opus", ".flac", ".aac", ".wma"}
LIM = dict(hnr=7.0, mono=1.7, noise=-50, quiet=-28, loud=-14, jump=7, silence=5.0, slow=2.8, fast=7.5, word=0.45)
SEV = {"брак": 2, "послушать": 1, "совет": 0}
NUM = re.compile("(ноль|нол|один|одн|два|две|дву|три|тре|четыр|пят|шест|сем|восьм|восем|девят|десят|сорок|сто$|ста$|двест|тысяч|миллион|перв|втор|трет|zero|one|two|three|four|five|six|seven|eight|nine|ten|eleven|twel|thir|fif|twen|hundred|thousand)")
_model = {}
db = lambda v: float(20 * np.log10(np.sqrt(np.mean(np.square(v, dtype=np.float64))) + 1e-9)) if len(v) else -180.0
tc = lambda s: f"{int(s) // 3600}:{int(s) % 3600 // 60:02}:{int(s) % 60:02}"
norm = lambda s: re.findall(r"[a-zа-яіїєґ0-9]+", s.lower().replace("ё", "е"))

def blocks(path, limit=None, size=600):
    """Файл кусками по ~10 минут (моно, родная частота), разрез в тихом месте: длинная книга не съест память."""
    with av.open(str(path)) as f:
        st = f.streams.audio[0]; sr = st.rate; rs = av.AudioResampler(format="flt", layout="mono", rate=sr)
        buf, n, t = [], 0, 0.0
        for fr in f.decode(st):
            for o in rs.resample(fr):
                a = o.to_ndarray().reshape(-1); buf.append(a); n += len(a)
            if limit and t + n / sr >= limit: break
            if n >= size * sr:
                x = np.concatenate(buf); w = sr // 5; tail = x[-10 * sr:]
                k = int(np.argmin([np.abs(tail[i:i + w]).mean() for i in range(0, len(tail) - w, w)])) * w + w // 2 + len(x) - len(tail)
                yield sr, t, x[:k]; t += k / sr; buf = [x[k:]]; n = len(buf[0])
        if n: yield sr, t, np.concatenate(buf)

def whisper(name):
    if name not in _model:
        from faster_whisper import WhisperModel
        try:
            import ctranslate2
            gpu = ctranslate2.get_cuda_device_count() > 0
        except Exception: gpu = False
        m = None
        if gpu:
            try:
                m = WhisperModel(name, device="cuda", compute_type="int8_float16")
                list(m.transcribe(np.zeros(16000, np.float32), language="en")[0])      # библиотеки CUDA могут отсутствовать
            except Exception as e: print("Видеокарта не подошла, считаю на процессоре:", str(e)[:120]); m = None
        _model[name] = m or WhisperModel(name, device="cpu", compute_type="int8")
    return _model[name]

def clicks(x, sr):
    """Щелчок: одиночный всплеск короче 2 мс, которого нет ни до, ни после."""
    y = np.abs(ss.sosfilt(ss.butter(4, min(5000, sr * .4), "high", fs=sr, output="sos"), x)); h = max(1, sr // 1000)
    m = y[:len(y) // h * h].reshape(-1, h).max(1); out = []
    for i in np.where(m > .04)[0]:
        if i < 16 or i > len(m) - 17: continue
        if m[i] < m[i - 1] or m[i] < m[i + 1]: continue
        if m[i] > 9 * max(np.r_[m[i - 15:i - 1], m[i + 2:i + 16]].max(), 1e-4): out.append(i * h / sr)
    return out

def ears():
    """Большие уши: Audiobox Aesthetics (качество и приятность 1–10) и PANNs (527 видов звуков)."""
    if "ears" not in _model:
        import csv, urllib.request, torch
        H = Path.home() / "panns_data"; H.mkdir(exist_ok=True)      # panns_inference качает через wget, которого нет в Windows
        for n, u, size in [("class_labels_indices.csv", "https://raw.githubusercontent.com/qiuqiangkong/audioset_tagging_cnn/master/metadata/class_labels_indices.csv", 1e4), ("Cnn14_mAP=0.431.pth", "https://zenodo.org/record/3987831/files/Cnn14_mAP%3D0.431.pth?download=1", 3e8)]:
            if not (H / n).exists() or (H / n).stat().st_size < size:
                print("  качаю", n, file=sys.stderr, flush=True); urllib.request.urlretrieve(u, H / (n + ".part")); os.replace(H / (n + ".part"), H / n)
        load = torch.load; torch.load = lambda *a, **k: load(*a, **{**k, "weights_only": False})
        try:
            from panns_inference import AudioTagging
            from audiobox_aesthetics.infer import initialize_predictor
            _model["ears"] = AudioTagging(checkpoint_path=str(H / "Cnn14_mAP=0.431.pth"), device="cuda" if torch.cuda.is_available() else "cpu"), [r["display_name"] for r in csv.DictReader(open(H / "class_labels_indices.csv", encoding="utf-8"))], initialize_predictor()
        finally: torch.load = load
    return _model["ears"]

OK = re.compile("speech|narrat|conversation|monolog|male|female|child speaking|synthesizer|inside|outside|silence|whisper|sidetone|breath|sigh|music|clicking|tongue|mouth|writing|recording", re.I)

def check(path, text=None, lang="ru", model="small", words=True, minutes=None, full=False):
    path = Path(path); P, W, segs, mins, rms, tot, peak = [], [], [], [], [], 0.0, 0.0
    add = lambda t, kind, sev, msg, fix, end=None: P.append(dict(t=round(float(t), 1), end=round(float(end or t), 1), time=tc(t), kind=kind, severity=sev, what=msg, fix=fix))
    floor, carry, qual, music = [], None, [], []
    for sr, t0, x in blocks(path, minutes and minutes * 60):
        tot = t0 + len(x) / sr; peak = max(peak, float(np.abs(x).max())); h = sr // 20
        e = np.array([db(x[i:i + h]) for i in range(0, len(x) - h, h)]) if len(x) > h else np.array([-180.0])
        sp = e > max(np.percentile(e, 90) - 28, -55); rms += list(e[sp]); q = e[~sp]; floor += list(q[q > -100])
        # тишина (с переходом через границу куска)
        s = 0 if carry is not None else None; beg = carry
        for i, v in enumerate(sp):
            if not v and s is None: s, beg = i, t0 + i * .05
            elif v and s is not None:
                L = t0 + i * .05 - beg
                if L > LIM["silence"] and beg > .5: add(beg, "тишина", "брак" if L > 12 else "послушать", f"тишина {L:.0f} с", "вырезать паузу или проверить, не пропал ли кусок", beg + L)
                s = None
        carry = beg if s is not None else None
        # перегруз
        w = sr; c = [int((np.abs(x[i:i + w]) > .985).sum()) for i in range(0, len(x), w)]
        for i, v in enumerate(c):
            if v > 20: add(t0 + i, "перегруз", "брак", "звук перегружен, хрипит на громких местах", "уменьшить громкость и озвучить заново: срезанный звук не восстановить")
        for t in clicks(x, sr): add(t0 + t, "щелчок", "послушать", "щелчок или обрыв", "переозвучить фразу или вырезать щелчок")
        # голос: окно 30 с
        for a in range(0, max(1, len(x) - 5 * sr), 30 * sr):
            v = x[a:a + 30 * sr].astype(np.float64)
            if len(v) < 5 * sr: continue
            so = parselmouth.Sound(v, sr); f0 = so.to_pitch(.02, 65, 400).selected_array["frequency"]; f0 = f0[f0 > 0]
            if len(f0) < 100: continue
            hn = so.to_harmonicity_cc(.02, 65).values; hn = hn[hn > -100]; se = np.array([db(v[i:i + h]) for i in range(0, len(v) - h, h)]); se = se[se > se.max() - 25]
            mins.append(dict(t=t0 + a / sr, hnr=float(np.mean(hn)), tone=float(np.std(12 * np.log2(f0 / np.median(f0)))), f0=float(np.median(f0)), db=float(np.mean(se))))
        if full:
            import torch
            tag, lab, aes = ears(); g = np.gcd(sr, 32000); z = ss.resample_poly(x, 32000 // g, sr // g).astype(np.float32); N = 320000
            for a in range(0, len(z), N):
                v = z[a:a + N]
                if len(v) < 3 * 32000 or db(v) < -50: continue
                o = tag.inference(np.pad(v, (0, N - len(v)))[None])[0][0]
                for i in np.argsort(o)[::-1][:4]:
                    if o[i] > .25 and not OK.search(lab[i]): add(t0 + a / 32000, "посторонний звук", "послушать", f"похоже на «{lab[i]}» ({o[i]:.0%})", "проверить, нужен ли этот звук", t0 + a / 32000 + 10)
                    if o[i] > .5 and lab[i] == "Music": music.append(t0 + a / 32000)
                if a // N % 3 == 0:       # качество — выборочно, 10 с из каждых 30
                    q = aes.forward([{"path": torch.from_numpy(v * (10 ** ((-20 - db(v)) / 20)))[None], "sample_rate": 32000}])[0]; qual.append((t0 + a / 32000, q["PQ"], q["CE"]))
        if words:
            g = np.gcd(sr, 16000); y = ss.resample_poly(x, 16000 // g, sr // g).astype(np.float32)
            def hear(y, o, vad):
                for z in whisper(model).transcribe(y, language=None if lang == "auto" else lang, word_timestamps=True, vad_filter=vad, condition_on_previous_text=False)[0]:
                    ww = [(o + q.start, o + q.end, q.word.strip(), q.probability) for q in z.words or []]
                    yield dict(t=o + z.start, e=o + z.end, tx=z.text.strip(), p=float(np.mean([q[3] for q in ww])) if ww else 0, w=ww)
            new = list(hear(y, t0, True)); cov = np.zeros(len(sp), bool)
            for s in new:
                for q in s["w"]: cov[max(0, int((q[0] - t0) * 20) - 4):int((q[1] - t0) * 20) + 5] = True
            # распознаватель иногда сам теряет фразы: где голос есть, а слов нет — слушаем ещё раз отдельно
            idx = np.where(sp & ~cov)[0]; extra = []
            for g in np.split(idx, np.where(np.diff(idx) > 12)[0] + 1) if len(idx) else []:
                if len(g) < 16: continue
                a, b = max(0, g[0] * .05 - .3), g[-1] * .05 + .35
                for s in hear(np.pad(y[int(a * 16000):int(b * 16000)], 8000), t0 + a - .5, False):
                    s["w"] = [q for q in s["w"] if not any(abs(q[0] - v[0]) < .3 and norm(q[2]) == norm(v[2]) for n_ in new for v in n_["w"])]
                    if s["w"] and s["p"] > .35: s["tx"] = " ".join(q[2] for q in s["w"]); extra.append(s)
            new = sorted(new + extra, key=lambda s: s["t"]); segs += new; W += sorted((q for s in new for q in s["w"]), key=lambda q: q[0])
        print(f"  {path.name}: проверено {tc(tot)}", file=sys.stderr, flush=True)
    if not rms: raise ValueError("в файле не найден голос")
    r_db, n_db = float(10 * np.log10(np.mean(10 ** (np.array(rms) / 10)))), float(np.median(floor)) if floor else -90.0
    if r_db < LIM["quiet"]: add(0, "громкость", "послушать", f"книга тихая ({r_db:.0f} дБ)", "поднять до −20 дБ (норма аудиокниг −23…−18)")
    if r_db > LIM["loud"]: add(0, "громкость", "послушать", f"книга слишком громкая ({r_db:.0f} дБ)", "опустить до −20 дБ")
    if n_db > LIM["noise"]: add(0, "шум", "послушать", f"слышен фон в паузах ({n_db:.0f} дБ, нужно тише −60)", "шумоподавление")
    if mins:
        md, mh = np.median([m["db"] for m in mins]), np.median([m["hnr"] for m in mins])
        for m in mins:
            if abs(m["db"] - md) > LIM["jump"]: add(m["t"], "громкость", "послушать", f"кусок {'тише' if m['db'] < md else 'громче'} остальных на {abs(m['db'] - md):.0f} дБ", "выровнять громкость", m["t"] + 30)
            if m["hnr"] < mh - 4 and m["hnr"] < 11: add(m["t"], "хрип", "послушать", "голос здесь грязнее, чем в остальной книге", "переозвучить кусок", m["t"] + 30)
        if mh < LIM["hnr"]: add(0, "хрип", "послушать", f"голос хриплый по всей книге (чистота {mh:.1f} дБ, хорошо от 10)", "взять другой голос")
        flat = [m for m in mins if m["tone"] < LIM["mono"]]
        if len(flat) > len(mins) / 2: add(0, "монотонно", "послушать", "читает почти на одной ноте", "живее голос или разная скорость фраз")
        else: [add(m["t"], "монотонно", "совет", "ровная интонация", "переслушать", m["t"] + 30) for m in flat]
    if qual:
        mq = float(np.median([q[1] for q in qual]))
        for t, q, _ in qual:
            if q < mq - 1.2: add(t, "качество", "послушать", f"звук хуже остальной книги ({q:.1f} против {mq:.1f} из 10)", "переслушать, при браке переозвучить", t + 10)
        if mq < 6: add(0, "качество", "послушать", f"общее качество звука низкое ({mq:.1f} из 10)", "другой голос или чистка звука")
    syl = lambda s: len(re.findall("[аеёиоуыэюяіїєaeiouy]", s.lower())); rate = None
    if words:
        for s in segs:
            d = s["e"] - s["t"]; s["r"] = syl(s["tx"]) / max(d, .2)
            if s["p"] < LIM["word"] and len(s["w"]) >= 3: add(s["t"], "неразборчиво", "послушать", f"плохо слышно слова: «{s['tx'][:70]}»", "переслушать, при браке переозвучить", s["e"])
        L = [s for s in segs if s["e"] - s["t"] > 2]
        if L:
            rate = float(np.median([s["r"] for s in L]))
            if rate > LIM["fast"]: add(0, "темп", "послушать", f"тараторит ({rate:.1f} слогов/с, спокойно — 4–6)", "замедлить голос")
            if rate < LIM["slow"]: add(0, "темп", "послушать", f"тянет ({rate:.1f} слогов/с)", "ускорить голос")
        # повтор: 4+ слова подряд прозвучали дважды
        n = [(q, i) for i, w in enumerate(W) for q in norm(w[2])]; i = 0; k = [a for a, _ in n]; src = norm(Path(text).read_text(encoding="utf-8", errors="ignore")) if text else None; st = " ".join(src) if src else ""
        while i < len(k):
            hit = next((z for z in range(min(25, (len(k) - i) // 2), 3, -1) if k[i:i + z] == k[i + z:i + 2 * z]), 0)
            if hit:
                ph = " ".join(k[i:i + hit])
                if f"{ph} {ph}" not in st: add(W[n[i + hit][1]][0], "повтор", "брак", f"фраза сказана дважды: «{ph[:70]}»", "вырезать повтор или переозвучить")
                i += hit
            else: i += 1
        if src and k:
            cut = len(k) < len(src) * .9 and minutes; o = difflib.SequenceMatcher(None, src, k, autojunk=len(src) > 5000).get_opcodes()
            for op, a, b, c, d in o:
                if op == "equal" or (cut and b == len(src)): continue
                t = W[n[min(c, len(n) - 1)][1]][0]; lost, more = b - a, d - c
                if any(q.isdigit() for q in k[c:d]): lost -= sum(bool(NUM.match(q)) for q in src[a:b])   # «шестьдесят» услышано как «60»
                gap = t - (W[n[c - 1][1]][1] if c else 0)
                if lost - more >= 3 and more == 0 and gap > lost * .22 + 1: add(t - gap, "неразборчиво", "послушать", f"не удалось расслышать: «{' '.join(src[a:b])[:90]}»", "послушать: слова могли прозвучать тихо или пропасть", t)
                elif lost - more >= 3: add(t, "пропуск", "брак" if lost - more >= 6 else "послушать", f"не прозвучало: «{' '.join(src[a:b])[:90]}»", "переозвучить это место")
                elif more - lost >= 4: add(t, "лишнее", "послушать", f"нет в тексте: «{' '.join(k[c:d])[:90]}»", "проверить: лишние слова или другая редакция текста")
    P.sort(key=lambda p: (p["t"], p["kind"])); out = []
    for p in P:                                     # соседние одинаковые пометки — в одну
        q = next((q for q in reversed(out) if q["kind"] == p["kind"]), None)
        if q and p["t"] - q["end"] <= 2 and p["kind"] in ("перегруз", "щелчок", "громкость", "хрип", "монотонно") and p["t"] > 0 and q["t"] > 0: q["end"] = max(q["end"], p["end"]); continue
        out.append(p)
    bad = sum(p["severity"] == "брак" for p in out); look = sum(p["severity"] == "послушать" for p in out)
    R = dict(file=path.name, duration=tc(tot), verdict="брак" if bad else "послушать" if look else "хорошо", bad=bad, look=look,
             voice=dict(cleanness_db=round(float(np.median([m["hnr"] for m in mins])), 1), intonation=round(float(np.median([m["tone"] for m in mins])), 1), pitch_hz=round(float(np.median([m["f0"] for m in mins])))) if mins else None,
             loudness_db=round(r_db, 1), peak_db=round(20 * np.log10(peak + 1e-9), 1), noise_db=round(n_db, 1), syllables_per_s=round(rate, 1) if rate else None, problems=out)
    if qual: R.update(quality=round(mq, 1), pleasantness=round(float(np.median([q[2] for q in qual])), 1), music=bool(len(music) > 2))
    if words: R["transcript"] = " ".join(s["tx"] for s in segs)
    return R

def markdown(r):
    v = r["voice"] or {}; L = [f"# {r['file']}: {r['verdict'].upper()}", "", f"Длина {r['duration']}. Брак: {r['bad']}, послушать: {r['look']}.", "",
        f"- Чистота голоса: {v.get('cleanness_db', '—')} дБ (хорошо от 10)", f"- Живость интонации: {v.get('intonation', '—')} (живо от 2,5)", f"- Громкость: {r['loudness_db']} дБ (норма −23…−18), пик {r['peak_db']} дБ (норма до −3)",
        f"- Фон в паузах: {r['noise_db']} дБ (норма тише −60)", f"- Темп: {r['syllables_per_s'] or '—'} слогов/с (спокойно 4–6)", ""]
    if "quality" in r: L.insert(4, f"- Качество звука: {r['quality']} из 10, приятность: {r['pleasantness']} из 10" + (", есть музыка" if r["music"] else ""))
    if r["problems"]: L += ["| Время | Что | Важность | Подробно | Как исправить |", "|---|---|---|---|---|"] + [f"| {p['time']} | {p['kind']} | {p['severity']} | {p['what'].replace('|', '/')} | {p['fix']} |" for p in r["problems"]]
    return "\n".join(L + ["", "Ударения и актёрскую игру программа не проверяет, их нужно слушать самому."])

def main():
    for s in (sys.stdout, sys.stderr): hasattr(s, "reconfigure") and s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="+"); p.add_argument("--text"); p.add_argument("--lang", default="ru"); p.add_argument("--model", default="small"); p.add_argument("--minutes", type=float); p.add_argument("--no-words", action="store_true"); p.add_argument("--full", action="store_true", help="все уши"); p.add_argument("--out")
    a = p.parse_args(); F = [f for q in map(Path, a.files) for f in (sorted(x for x in q.rglob("*") if x.suffix.lower() in EXT) if q.is_dir() else [q])]; code = 0
    if a.text and len(F) > 1: p.error("--text работает с одним файлом; в папке положи текст рядом: глава1.mp3 + глава1.txt")
    if not F: p.error("аудиофайлы не найдены")
    for f in F:
        t = a.text or (f.with_suffix(".txt") if f.with_suffix(".txt").exists() else None)
        try: r = check(f, t, a.lang, a.model, not a.no_words, a.minutes, a.full)
        except Exception as e: print(f"{f.name}: НЕ ПРОВЕРЕН — {type(e).__name__}: {e}"); code = 3; continue
        d = Path(a.out) if a.out else f.parent; d.mkdir(parents=True, exist_ok=True); md = markdown(r)
        (d / f"{f.name}.report.md").write_text(md, encoding="utf-8"); (d / f"{f.name}.report.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8")
        print(md + "\n"); code = max(code, SEV[{"брак": "брак", "послушать": "послушать"}.get(r["verdict"], "совет")]) if code != 3 else 3
    sys.exit(code)

if __name__ == "__main__": main()
