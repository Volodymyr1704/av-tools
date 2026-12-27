"""Замер качества голоса (Praat): чистота HNR, дрожание jitter, неровность shimmer, высота, живость интонации.
voice_check.py a.wav [b.wav ...]   — больше HNR и меньше jitter/shimmer = чище; интонация 2.5-4 полутона = живой рассказ."""
import sys, subprocess, numpy as np, parselmouth
if len(sys.argv) < 2 or sys.argv[1] in ("-h", "--help"): raise SystemExit(__doc__)
from parselmouth.praat import call
print(f"{'файл':30} {'HNR дБ':>7} {'jitter%':>8} {'shimmer%':>9} {'F0 Гц':>6} {'интон.':>7}  пол")
for f in sys.argv[1:]:
    a = np.frombuffer(subprocess.check_output(["ffmpeg","-v","error","-i",f,"-ac","1","-ar","48000","-f","f32le","-"]), np.float32).astype(np.float64)
    s = parselmouth.Sound(a, 48000); p = s.to_pitch(0.01, 60, 350); f0 = p.selected_array["frequency"]; f0 = f0[f0 > 0]
    hnr = call(s.to_harmonicity_cc(0.01, 60), "Get mean", 0, 0); pp = call(s, "To PointProcess (periodic, cc)", 60, 350)
    j = call(pp, "Get jitter (local)", 0, 0, 0.0001, 0.02, 1.3) * 100; sh = call([s, pp], "Get shimmer (local)", 0, 0, 0.0001, 0.02, 1.3, 1.6) * 100
    md = np.median(f0); it = np.std(12 * np.log2(f0 / md))
    print(f"{f[-30:]:30} {hnr:7.1f} {j:8.2f} {sh:9.2f} {md:6.0f} {it:7.2f}  {'муж' if md < 160 else 'жен'}")
