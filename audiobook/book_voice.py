#!/usr/bin/env python3
"""Голосовая база для аудиокниг. Windows / macOS / Linux, ffmpeg не нужен. Сначала: python setup.py
python book_voice.py глава.txt глава1.wav [--voice narrator2] [--speed 1.0]
python book_voice.py "Короткий текст" проба.wav --voice deep
python book_voice.py --list
Из бота:  from book_voice import speak;  speak("текст или путь к .txt", "глава1.wav", voice="narrator2")
Длинный текст режется по предложениям, пустая строка в тексте = длинная пауза. Прервали — запусти снова: готовые куски не переделываются."""
import argparse, hashlib, json, os, re, shutil, subprocess, sys, tempfile
from pathlib import Path
H = Path(__file__).resolve().parent; V = H / ".venvs"; REF = H.parent / "voices"
VOICES = {"narrator2": ("omni", "★ главный: живой мужской рассказчик, русский и украинский; модель НЕкоммерческая (CC-BY-NC)"), "narrator": ("omni", "чище и ровнее; НЕкоммерческая"), "deep": ("omni", "низкий, глубокий; НЕкоммерческая"), "lively": ("omni", "энергичный; НЕкоммерческая"),
    "narrator2_en": ("n2en", "narrator2 на английском без русского акцента; образец тембра сделан некоммерческой моделью"), "am_michael": ("kokoro", "английский, американец, быстрый; можно продавать (Apache 2.0)"), "am_puck": ("kokoro", "английский, американец; можно продавать (Apache 2.0)"), "am_fenrir": ("kokoro", "английский, американец; можно продавать (Apache 2.0)"),
    "free_ru": ("multi", "русский голос, который можно продавать (Chatterbox, MIT)"), "turbo_en": ("turbo", "английский, живой, понимает [sigh] и [chuckle]; можно продавать (MIT)"),
    "aidar": ("silero", "русский, быстрый запасной; только НЕкоммерческое использование"), "eugene": ("silero", "русский, быстрый запасной; только НЕкоммерческое использование")}
GAP, PARA = .22, .7

def pieces(t, n=240):
    """[(текст, пауза после)]: по предложениям, длинное предложение — по запятым и словам."""
    out = []
    for para in re.split(r"\n\s*\n", t.replace("\r\n", "\n").strip()):
        q = ""
        for s in re.split(r"(?<=[.!?…])\s+", re.sub(r"\s+", " ", para).strip()):
            while len(s) > n:
                k = max(s.rfind(", ", 0, n) + 1, s.rfind("; ", 0, n) + 1) or s.rfind(" ", 0, n)
                if k <= 0: k = n
                if q: out.append([q, GAP]); q = ""
                out.append([s[:k].strip(), .08]); s = s[k:].strip()
            if q and len(q) + len(s) > n: out.append([q, GAP]); q = s
            else: q = (q + " " + s).strip()
        if q: out.append([q, PARA])
    return [(a, b) for a, b in out if re.search(r"\w", a)]

def py(env):
    for p in (V / env / "Scripts" / "python.exe", V / env / "bin" / "python"):
        if p.exists(): return str(p)
    raise RuntimeError(f"Голос не установлен. Запусти: python setup.py {env}")

def work(job):                                       # выполняется внутри окружения нужной модели
    import numpy as np, soundfile as sf
    J = json.loads(Path(job).read_text(encoding="utf-8")); eng, voice = J["engine"], J["voice"]
    todo = [i for i in J["items"] if not os.path.exists(i["out"])]
    if not todo: return
    if eng != "kokoro":
        import torch; dev = "cuda" if torch.cuda.is_available() else "cpu"
    if eng == "omni":
        from omnivoice import OmniVoice, VoiceClonePrompt
        m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map=dev, dtype=torch.float16 if dev == "cuda" else torch.float32); pr = VoiceClonePrompt.load(str(REF / f"{voice}.pt"))
        gen = lambda i: (np.asarray(m.generate(text=i["t"], voice_clone_prompt=pr, num_step=32, speed=J["speed"])[0], np.float32), 24000)
    elif eng == "kokoro":
        from kokoro_onnx import Kokoro
        k = Kokoro(str(V / "kokoro/kokoro.onnx"), str(V / "kokoro/voices.bin")); gen = lambda i: k.create(i["t"], voice=voice, speed=J["speed"], lang="en-us")
    elif eng == "vc":
        from chatterbox.vc import ChatterboxVC
        m = ChatterboxVC.from_pretrained(dev)
        def gen(i): torch.manual_seed(1); return m.generate(i["src"], target_voice_path=str(REF / "narrator2_en.wav")).squeeze().cpu().numpy(), m.sr
    elif eng == "turbo":
        from chatterbox.tts_turbo import ChatterboxTurboTTS
        m = ChatterboxTurboTTS.from_pretrained(device=dev); gen = lambda i: (m.generate(i["t"]).squeeze().cpu().numpy(), m.sr)
    elif eng == "multi":
        from chatterbox.mtl_tts import ChatterboxMultilingualTTS
        load = torch.load; torch.load = lambda *a, **k: load(*a, **{**k, "map_location": dev})
        m = ChatterboxMultilingualTTS.from_pretrained(device=dev); torch.load = load
        def gen(i): torch.manual_seed(7); return m.generate(i["t"], language_id="ru").squeeze().cpu().numpy(), m.sr
    elif eng == "silero":
        p = V / "silero" / "v4_ru.pt"
        if not p.exists(): torch.hub.download_url_to_file("https://models.silero.ai/models/tts/ru/v4_ru.pt", str(p))
        m = torch.package.PackageImporter(str(p)).load_pickle("tts_models", "model"); gen = lambda i: (m.apply_tts(text=i["t"], speaker=voice, sample_rate=48000).numpy(), 48000)
    for n, i in enumerate(todo, 1):
        a, sr = gen(i); a = np.asarray(a, np.float32).reshape(-1)
        if not len(a) or not np.isfinite(a).all(): raise RuntimeError("модель вернула пустой звук: " + i["t"][:60])
        on = np.where(np.abs(a) > .01 * np.abs(a).max())[0]; a = a[max(0, on[0] - sr // 25):on[-1] + sr // 12].copy()     # лишняя тишина по краям
        f = sr // 100; a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
        sf.write(i["out"] + ".part", a, sr, format="WAV"); os.replace(i["out"] + ".part", i["out"]); print(f"  {n}/{len(todo)}", file=sys.stderr, flush=True)

def join(items, out):
    import numpy as np, soundfile as sf
    P, sr = [], None
    for i in items:
        a, sr = sf.read(i["out"], dtype="float32"); v = a[np.abs(a) > .02]
        if len(v): a = a * (10 ** (-20 / 20) / max(np.sqrt(np.mean(v ** 2)), 1e-4))        # каждый кусок к −20 дБ: норма аудиокниг
        p = np.abs(a).max(); P += [np.tanh(a / .7) * .7 if p > .68 else a, np.zeros(int(sr * i["gap"]), np.float32)]
    sf.write(out, np.concatenate(P), sr, subtype="PCM_16"); print(f"{out}: {sum(map(len, P)) / sr:.1f} с")

def run(mode, env, arg):
    r = subprocess.run([py(env), str(Path(__file__).resolve()), mode, str(arg)], env={**os.environ, "PYTHONIOENCODING": "utf-8", "PYTHONUTF8": "1", "HF_HUB_DISABLE_PROGRESS_BARS": "1"})
    if r.returncode: raise RuntimeError(f"Озвучка не удалась ({env}), подробности выше")

def speak(text, out, voice="narrator2", speed=1.0):
    if voice not in VOICES: raise ValueError(f"Нет голоса {voice}. Есть: {', '.join(VOICES)}")
    try: t = Path(text).read_text(encoding="utf-8-sig") if len(str(text)) < 250 and Path(text).is_file() else str(text)
    except OSError: t = str(text)
    P = pieces(t)
    if not P: raise ValueError("Текст пустой")
    eng = VOICES[voice][0]; out = Path(out).resolve(); out.parent.mkdir(parents=True, exist_ok=True)
    if out.suffix.lower() != ".wav": raise ValueError("Имя готового файла должно кончаться на .wav")
    d = out.parent / f".{out.stem}_{hashlib.sha1(json.dumps([voice, speed, P]).encode()).hexdigest()[:10]}"; d.mkdir(exist_ok=True)
    def step(engine, env, v, tag, src=None):
        it = [dict(t=a, gap=g, out=str(d / f"{tag}{n:05}.wav"), src=src[n]["out"] if src else None) for n, (a, g) in enumerate(P)]
        j = d / f"{tag}.json"; j.write_text(json.dumps(dict(engine=engine, voice=v, speed=speed, items=it), ensure_ascii=False), encoding="utf-8"); run("--work", env, j); return it, j
    if eng == "n2en": py("chatter"); a, _ = step("kokoro", "kokoro", "am_michael", "k"); it, j = step("vc", "chatter", voice, "v", a); env = "chatter"
    else: env = {"turbo": "chatter", "multi": "chatter"}.get(eng, eng); it, j = step(eng, env, voice, "a")
    J = json.loads(j.read_text(encoding="utf-8")); J["final"] = str(out); j.write_text(json.dumps(J, ensure_ascii=False), encoding="utf-8"); run("--join", env, j)
    shutil.rmtree(d, ignore_errors=True); return str(out)

if __name__ == "__main__":
    for s in (sys.stdout, sys.stderr): hasattr(s, "reconfigure") and s.reconfigure(encoding="utf-8", errors="replace")
    if len(sys.argv) == 3 and sys.argv[1] == "--work": work(sys.argv[2]); sys.exit()
    if len(sys.argv) == 3 and sys.argv[1] == "--join": J = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8")); join(J["items"], J["final"]); sys.exit()
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("text", nargs="?"); p.add_argument("out", nargs="?"); p.add_argument("--voice", default="narrator2"); p.add_argument("--speed", type=float, default=1.0); p.add_argument("--list", action="store_true"); a = p.parse_args()
    if a.list: [print(f"{k:14}{v[1]}") for k, v in VOICES.items()]; sys.exit()
    if not a.text or not a.out: p.error("нужны текст и имя готового файла")
    try: speak(a.text, a.out, a.voice, a.speed)
    except (RuntimeError, ValueError) as e: sys.exit(f"Ошибка: {e}")
