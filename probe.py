"""Паспорт файла: разрешение, fps, кодеки, длительность, громкость (LUFS). probe.py file [file...] [--json]"""
import signal; signal.signal(signal.SIGPIPE, signal.SIG_DFL)
import sys, json
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): raise SystemExit(__doc__)
from avlib import probe, loudness
args = [a for a in sys.argv[1:] if not a.startswith("--")]
for f in args:
    i = probe(f)
    if i["has_audio"]:
        l = loudness(f); i.update(lufs=float(l["input_i"]), true_peak=float(l["input_tp"]), lra=float(l["input_lra"])) if l else None
    if "--json" in sys.argv: print(json.dumps(i, ensure_ascii=False)); continue
    print(f"== {f}")
    for k, v in i.items():
        if k != "path": print(f"  {k:13} {v}")
