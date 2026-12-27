#!/usr/bin/env python3
"""«Уши»: voice_judge.py a.wav b.mp3 ... — качество и приятность звука (Meta Audiobox Aesthetics, 1–10) + английский акцент (CommonAccent).
Проверено на 2 голосах с известным мнением пользователя (совпало) и 4 контрольных акцентах (4 из 4). Русского класса нет: низкий us/canada = слышен чужой акцент.
Это сравнение вариантов между собой, а не замена живому слушателю."""
import os, subprocess, sys, tempfile
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): print(__doc__); sys.exit(0)
py = "/opt/av-ears/ears/bin/python"
if os.environ.get("VJ") != "1":
    if not os.path.exists(py): sys.exit("Нет моделей: запусти install_ears.sh из репозитория av-tools")
    r = subprocess.run([py, __file__, *sys.argv[1:]], env={**os.environ, "VJ": "1"}, capture_output=True, text=True)
    print(r.stdout if r.returncode == 0 else r.stderr[-1500:]); sys.exit(r.returncode)
import torch, torchaudio
from audiobox_aesthetics.infer import initialize_predictor
from speechbrain.inference.classifiers import EncoderClassifier
d = tempfile.mkdtemp(); F = []
for i, f in enumerate(sys.argv[1:]):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f, "-ar", "16000", "-ac", "1", "-af", "loudnorm=I=-18", f"{d}/{i}.wav"], check=True); F.append(f"{d}/{i}.wav")
q = initialize_predictor().forward([{"path": f} for f in F])
c = EncoderClassifier.from_hparams(source="Jzuluaga/accent-id-commonaccent_ecapa", savedir="/opt/av-ears/accent"); c.hparams.label_encoder.expect_len(16)
print(f"{'файл':28}{'качество':>9}{'приятность':>11}  акцент")
for n, f, s in zip(sys.argv[1:], F, q):
    w, _ = torchaudio.load(f); o = c.classify_batch(w)[0][0]; v, i = torch.topk(o, 3)
    print(f"{os.path.basename(n)[:27]:28}{s['PQ']:9.2f}{s['CE']:11.2f}  " + ", ".join(f"{c.hparams.label_encoder.ind2lab[int(j)]} {float(o[j]):.2f}" for j in i))
