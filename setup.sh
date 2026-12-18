#!/bin/bash
# Установка av-tools: bash setup.sh   (Ubuntu 24.04, root)
set -e
apt-get update -qq || true
apt-get install -y -qq ffmpeg tesseract-ocr tesseract-ocr-rus tesseract-ocr-ukr fonts-montserrat fonts-roboto fonts-inter fonts-noto-color-emoji >/dev/null || true
pip install -q panns-inference librosa openai-whisper pytesseract "opencv-python-headless<5" pyyaml omegaconf edge-tts praat-parselmouth omnivoice soundfile
SRC="$(cd "$(dirname "$0")" && pwd)"
mkdir -p /opt/av-tools ~/.claude && cp "$SRC"/*.py /opt/av-tools/ && mkdir -p /opt/av-tools/voices && cp "$SRC"/voices/*.pt /opt/av-tools/voices/ && cp -r "$SRC"/characters /opt/av-tools/ && chmod +x /opt/av-tools/*.py
python3 - "$SRC/CLAUDE.md" <<'PY'
import sys, os, re
p = os.path.expanduser("~/.claude/CLAUDE.md"); old = open(p).read() if os.path.exists(p) else ""
old = re.sub(r"<!-- av-tools -->.*?<!-- /av-tools -->\n?", "", old, flags=re.S)
old = re.sub(r"# Аудио-инструменты для видео: python3 /opt/av-tools.*?(\n(?!- ).*|$)", "", old, flags=re.S)  # старая версия
open(p, "w").write(old.rstrip() + ("\n\n" if old.strip() else "") + "<!-- av-tools -->\n" + open(sys.argv[1]).read() + "<!-- /av-tools -->\n")
PY
# заранее скачать модели (Whisper small+medium, PANNs) — чтобы работали сразу
python3 -c "import whisper; whisper.load_model('small'); whisper.load_model('medium')" >/dev/null 2>&1 || true
python3 - >/dev/null 2>&1 <<'PY' || true
import torch; _l = torch.load; torch.load = lambda *x, **k: _l(*x, **{**k, "weights_only": False})
from panns_inference import AudioTagging, SoundEventDetection
AudioTagging(checkpoint_path=None, device="cpu"); SoundEventDetection(checkpoint_path=None, device="cpu")
import os; os.makedirs(os.path.expanduser('~/.cache/silero'), exist_ok=True)
for c, m in [('ru','v4_ru'),('ua','v4_ua')]:
    p = os.path.expanduser(f'~/.cache/silero/{m}.pt')
    if not os.path.exists(p): torch.hub.download_url_to_file(f'https://models.silero.ai/models/tts/{c}/{m}.pt', p)
PY
# OmniVoice (живой голос): скачать модель заранее (~2-3 ГБ)
python3 -c "import torch; from omnivoice import OmniVoice; OmniVoice.from_pretrained('k2-fsa/OmniVoice', device_map='cpu', dtype=torch.float32)" >/dev/null 2>&1 || true
echo "av-tools установлен в /opt/av-tools"
