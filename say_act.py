#!/usr/bin/env python3
"""Английская озвучка С АКТЁРСКОЙ ИГРОЙ, без видеокарты. Голос и эмоция описываются словами.
say_act.py script.json папка [--takes 1]  ->  000.wav, 001.wav ...
script.json: {"cast": {"danny": {"voice": "A man in his late twenties, American, warm raspy low voice", "ref": "ref.wav"(необяз.)}},
              "lines": [{"who": "danny", "how": "soft, forgiving, small smile", "t": "I know."}, ...]}
Играет Qwen3-TTS VoiceDesign (Apache 2.0), тембр персонажа держит Chatterbox VC (MIT, неслышный водяной знак Perth) — обе лицензии допускают монетизацию.
Без ref эталоном тембра становится самая длинная фраза персонажа и сохраняется как ref_имя.wav: передавай её в ref в следующих выпусках.
Около 7-8 с работы на 1 с речи на 2 ядрах, нужно ~6 ГБ памяти. --takes 3 — несколько дублей (NNN_k.wav). После записи прогони ears.py."""
import argparse, json, os, subprocess, sys
H = os.environ.get("AV_EARS", "/opt/av-ears")
p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("script"); p.add_argument("out"); p.add_argument("--takes", type=int, default=1); p.add_argument("--stage", help=argparse.SUPPRESS); a = p.parse_args()
S = json.load(open(a.script)); L, C = S["lines"], S["cast"]; raw = f"{a.out}/raw"; os.makedirs(raw, exist_ok=True)
name = lambda i, k: f"{i:03d}" + (f"_{k}" if a.takes > 1 else "") + ".wav"
if not a.stage:
    for st, env in (("act", "qw"), ("timbre", "tts")):
        py = f"{H}/{env}/bin/python"
        if not os.path.exists(py): sys.exit(f"Нет {py}: запусти install_ears.sh")
        subprocess.run([py, os.path.abspath(__file__), a.script, a.out, "--takes", str(a.takes), "--stage", st], check=True)
    sys.exit()
import soundfile as sf, torch, numpy as np
if a.stage == "act":
    from qwen_tts import Qwen3TTSModel
    m = Qwen3TTSModel.from_pretrained("Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign", device_map="cpu", dtype=torch.bfloat16)
    for i, l in enumerate(L):
        for k in range(a.takes):
            f = f"{raw}/{name(i, k)}"
            if os.path.exists(f): continue          # можно продолжить после остановки
            torch.manual_seed(3 + k); y, sr = m.generate_voice_design(text=l["t"], language="English", instruct=f'{C[l["who"]]["voice"]}. {l.get("how", "")}')
            sf.write(f, y[0], sr); print("игра", i, k, round(len(y[0]) / sr, 2), "с", flush=True)
else:
    from chatterbox.vc import ChatterboxVC
    m = ChatterboxVC.from_pretrained("cpu"); ref = {}
    for w in C:
        if C[w].get("ref"): ref[w] = C[w]["ref"]; continue
        mine = [i for i, l in enumerate(L) if l["who"] == w]
        if not mine: continue
        b = max(mine, key=lambda i: sf.info(f"{raw}/{name(i, 0)}").duration); ref[w] = f"{a.out}/ref_{w}.wav"; sf.write(ref[w], *sf.read(f"{raw}/{name(b, 0)}"))
    for i, l in enumerate(L):
        for k in range(a.takes):
            x, sr = sf.read(f"{raw}/{name(i, k)}"); z = np.zeros(int(.4 * sr)); t = f"{a.out}/.in.wav"; sf.write(t, np.concatenate([z, x, z]), sr); torch.manual_seed(1)
            y = m.generate(t, target_voice_path=ref[l["who"]]).squeeze().numpy(); s = int(.36 * m.sr); sf.write(f"{a.out}/{name(i, k)}", y[s:s + int((len(x) / sr + .1) * m.sr)], m.sr); print("тембр", i, k, flush=True)
    os.remove(t)
