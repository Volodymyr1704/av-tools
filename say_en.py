#!/usr/bin/env python3
"""Английская озвучка без видеокарты.
say_en.py "text" out.wav [--voice am_michael] [--speed 1.0]           Kokoro (Apache 2.0), быстрее реального времени
say_en.py "text" out.wav --engine turbo [--ref голос.wav]             Chatterbox Turbo (MIT), живее, теги [sigh] [chuckle] [laugh]; ~3 с на 1 с речи
say_en.py --script s.json папка                                       [{"t":"...","sp":1.0,"v":"am_michael"}, ...] -> seg0.wav, seg1.wav ... (Kokoro, модель грузится один раз)
Американские мужские: am_michael am_fenrir am_puck am_onyx; британский bm_george. Turbo ставит в звук неслышный водяной знак Perth."""
import argparse, json, os, subprocess, sys
H = "/opt/av-ears"
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("text", nargs="?"); p.add_argument("out"); p.add_argument("--voice", default="am_michael"); p.add_argument("--speed", type=float, default=1.0)
p.add_argument("--engine", default="kokoro", choices=["kokoro", "turbo"]); p.add_argument("--ref"); p.add_argument("--script")
a = p.parse_args()
if not a.script and not a.text: p.error("нужен текст или --script")
py = f"{H}/{'kk' if a.engine == 'kokoro' else 'tts'}/bin/python"
if os.environ.get("SAY_EN") != "1":
    if not os.path.exists(py): sys.exit("Нет моделей: запусти install_ears.sh из репозитория av-tools")
    sys.exit(subprocess.run([py, __file__, *sys.argv[1:]], env={**os.environ, "SAY_EN": "1"}).returncode)
import soundfile as sf
if a.engine == "kokoro":
    from kokoro_onnx import Kokoro
    k = Kokoro(f"{H}/kokoro/kokoro.onnx", f"{H}/kokoro/voices.bin")
    if a.script: os.makedirs(a.out, exist_ok=True)
    jobs = [(s["t"], s.get("v", a.voice), s.get("sp", 1.0), f"{a.out}/seg{i}.wav") for i, s in enumerate(json.load(open(a.script)))] if a.script else [(a.text, a.voice, a.speed, a.out)]
    for t, v, sp, o in jobs:
        w, sr = k.create(t, voice=v, speed=sp, lang="en-gb" if v[0] == "b" else "en-us"); sf.write(o, w, sr); print(o, round(len(w) / sr, 2), "с")
else:
    from chatterbox.tts_turbo import ChatterboxTurboTTS
    m = ChatterboxTurboTTS.from_pretrained(device="cpu"); w = m.generate(a.text, audio_prompt_path=a.ref).squeeze().numpy()
    sf.write(a.out, w, m.sr); print(a.out, round(len(w) / m.sr, 2), "с")
