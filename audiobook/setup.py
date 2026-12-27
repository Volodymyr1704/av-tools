#!/usr/bin/env python3
"""Установка голосов и проверки. Windows / macOS / Linux.
python setup.py            — всё: проверка книг (полная) + все голоса
python setup.py check omni — только выбранное: check (уши), omni (narrator2, narrator, deep, lively), kokoro (английские), chatter (narrator2 на английском без акцента, turbo), silero (быстрый запасной)
Каждому набору своё окружение в папке .venvs рядом: у моделей несовместимые версии библиотек. Есть видеокарта NVIDIA — ставится версия для неё."""
import os, shutil, subprocess, sys, urllib.request
from pathlib import Path
H = Path(__file__).resolve().parent; V = H / ".venvs"
SETS = {"check": ["-r", str(H / "requirements-full.txt")], "omni": ["omnivoice", "soundfile"], "kokoro": ["kokoro-onnx>=0.4.9", "soundfile"],
        "chatter": ["chatterbox-tts", "soundfile", "setuptools<81"], "silero": ["torch", "numpy", "soundfile", "omegaconf"]}
def main():
    if {"-h", "--help"} & set(sys.argv): return print(__doc__)
    want = sys.argv[1:] or list(SETS); bad = [w for w in want if w not in SETS]
    if bad: sys.exit(f"Нет такого набора: {bad}. Есть: {', '.join(SETS)}")
    uv = shutil.which("uv")
    if not uv:
        subprocess.run([sys.executable, "-m", "pip", "install", "-q", "uv"], check=True)
        uv = shutil.which("uv") or next((str(p) for p in [Path(sys.executable).parent / "uv.exe", Path(sys.executable).parent / "Scripts/uv.exe", Path(sys.executable).parent / "uv"] if p.exists()), None)
        if not uv: sys.exit("Не нашёл uv после установки: открой новое окно терминала и запусти ещё раз")
    gpu = ["--torch-backend=auto"] if shutil.which("nvidia-smi") else []
    if "chatter" in want and "kokoro" not in want: want.append("kokoro")      # английский narrator2 состоит из двух частей
    for w in want:
        print(f"== {w}", flush=True); e = V / w
        if not e.exists(): subprocess.run([uv, "venv", "-q", "-p", "3.11", str(e)], check=True)
        subprocess.run([uv, "pip", "install", "-q", *(gpu if w != "kokoro" else []), *SETS[w]], check=True, env={**os.environ, "VIRTUAL_ENV": str(e)})
        if w == "kokoro":
            for n, u in [("kokoro.onnx", "kokoro-v1.0.onnx"), ("voices.bin", "voices-v1.0.bin")]:
                if not (e / n).exists(): urllib.request.urlretrieve("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/" + u, e / (n + ".part")); os.replace(e / (n + ".part"), e / n)
    print("Готово:", ", ".join(want), "\nМодели голосов скачаются сами при первом запуске.")
if __name__ == "__main__": main()
