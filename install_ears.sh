#!/bin/bash
# Английские голоса (Kokoro, Chatterbox Turbo) и «уши» (Audiobox Aesthetics, CommonAccent). Нужны uv и ~14 ГБ диска.
set -e; mkdir -p /opt/av-ears/kokoro; cd /opt/av-ears
uv venv -q -p 3.11 kk;   VIRTUAL_ENV=$PWD/kk   uv pip install -q "kokoro-onnx>=0.4.9" soundfile
uv venv -q -p 3.11 tts;  VIRTUAL_ENV=$PWD/tts  uv pip install -q chatterbox-tts soundfile "setuptools<81"
uv venv -q -p 3.11 qw;   VIRTUAL_ENV=$PWD/qw   uv pip install -q torch torchaudio --index-url https://download.pytorch.org/whl/cpu; VIRTUAL_ENV=$PWD/qw uv pip install -q "qwen-tts==0.1.1" soundfile   # say_act.py: игра по описанию
uv venv -q -p 3.11 ears; VIRTUAL_ENV=$PWD/ears uv pip install -q torch==2.6.0 torchaudio==2.6.0 audiobox_aesthetics speechbrain "huggingface_hub<1" soundfile requests
B=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
curl -fsSL -o kokoro/kokoro.onnx $B/kokoro-v1.0.onnx; curl -fsSL -o kokoro/voices.bin $B/voices-v1.0.bin
