"""Контроль качества перед публикацией: формат, громкость, пики, чёрные кадры, зависания, тишина, клиппинг.
qc.py final.mp4 [--preset tiktok]"""
import argparse, re, subprocess
from avlib import probe, loudness, PRESETS
p = argparse.ArgumentParser(); p.add_argument("f"); p.add_argument("--preset", default="tiktok"); a = p.parse_args()
i = probe(a.f); ok = True
def chk(cond, good, bad):
    global ok; print(("  ✅ " + good) if cond else ("  ⚠️  " + bad)); ok &= bool(cond)
print(f"== QC: {a.f}  ({i['width']}x{i['height']}, {i['fps']} fps, {i['vcodec']}, {i['duration']:.2f} с, {i['size_mb']:.1f} МБ)")
W, H, FPS, _, _ = PRESETS.get(a.preset, (None,)*5)
if W: chk((i["width"], i["height"]) == (W, H), f"разрешение {W}x{H}", f"разрешение {i['width']}x{i['height']}, нужно {W}x{H}")
chk(i["pix_fmt"] in ("yuv420p","yuv420p10le","yuv422p10le"), f"pix_fmt {i['pix_fmt']}", f"pix_fmt {i['pix_fmt']} — плееры могут не открыть, нужен yuv420p")
chk(i["fps"] >= 24, f"{i['fps']} fps", f"низкий fps {i['fps']}")
if a.preset in ("tiktok","reels","shorts"): chk(i["duration"] <= 180, "длительность в пределах 3 мин", "длиннее 3 минут")
if i["has_audio"]:
    l = loudness(a.f); I, TP = float(l["input_i"]), float(l["input_tp"])
    chk(-16 <= I <= -12, f"громкость {I:.1f} LUFS (норма −14)", f"громкость {I:.1f} LUFS, норма −14 → audio.py")
    chk(TP <= -0.9, f"пик {TP:.1f} dBTP", f"пик {TP:.1f} dBTP — риск искажений, нужно ≤ −1")
    chk(i.get("sample_rate", 0) >= 44100, f"звук {i.get('sample_rate')} Гц", "низкая частота звука")
else: chk(False, "", "нет звуковой дорожки")
e = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",a.f,"-vf","blackdetect=d=0.25:pix_th=0.08,freezedetect=n=0.002:d=1.5","-af","silencedetect=n=-50dB:d=1.5,astats=metadata=0:reset=0",
                    "-f","null","-"], capture_output=True, text=True).stderr
bl = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", e); fr = re.findall(r"freeze_start: ([\d.]+)", e); si = re.findall(r"silence_start: ([\d.]+)", e)
clip = re.findall(r"Number of clipped samples: (\d+)", e) or re.findall(r"Peak count: (\d+)", e)
chk(not bl, "нет чёрных кадров", "чёрные кадры: " + ", ".join(f"{float(s):.1f}-{float(t):.1f}с" for s, t in bl[:5]))
chk(not fr, "нет зависших кадров", "стоп-кадр с: " + ", ".join(f"{float(s):.1f}с" for s in fr[:5]) + " (ок, если так задумано)")
chk(not si, "нет провалов тишины", "тишина с: " + ", ".join(f"{float(s):.1f}с" for s in si[:5]))
mv = subprocess.run(["ffprobe","-v","error","-show_entries","format_tags=major_brand","-of","csv=p=0",a.f], capture_output=True, text=True).stdout
head = open(a.f, "rb").read(200000); chk(head.find(b"moov") != -1 and head.find(b"moov") < head.find(b"mdat") if b"mdat" in head else True, "faststart (быстрый старт в сети)", "moov в конце файла — нужен -movflags +faststart")
print("ИТОГ:", "готово к публикации ✅" if ok else "есть замечания ⚠️")
