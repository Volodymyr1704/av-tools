"""Смена формата кадра: 16:9 -> 9:16 и т.д.
reframe.py in.mp4 out.mp4 [--to 9:16|1:1|4:5|16:9] [--mode blur|crop|face|fit] [--width 1080] [--x 0.5]
  blur : картинка целиком + размытый фон (без потерь содержания)
  crop : обрезка по центру (или --x 0.3 — смещение)
  face : обрезка, которая следит за лицом (плавно)
  fit  : вписать с чёрными полями"""
import argparse, subprocess, json
from avlib import probe, color_tags
p = argparse.ArgumentParser(); p.add_argument("i"); p.add_argument("o"); p.add_argument("--to", default="9:16")
p.add_argument("--mode", default="blur", choices=["blur","crop","face","fit"]); p.add_argument("--width", type=int); p.add_argument("--x", type=float, default=0.5)
p.add_argument("--crf", default="16")
a = p.parse_args()
info = probe(a.i); iw, ih = info["width"], info["height"]
rw, rh = map(int, a.to.split(":"))
W = a.width or (1080 if rw <= rh else 1920); W -= W % 2; H = int(W * rh / rw); H -= H % 2
def enc(vf, extra=[]):
    subprocess.run(["ffmpeg","-v","error","-y","-i",a.i,*extra,"-vf" if "[" not in vf else "-filter_complex",vf,*(["-map","[v]","-map","0:a?"] if "[" in vf else []),
                    "-c:v","libx264","-preset","slow","-crf",a.crf,"-pix_fmt","yuv420p",*color_tags(),"-c:a","copy","-movflags","+faststart",a.o], check=True)
if a.mode == "fit":
    enc(f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
elif a.mode == "blur":
    enc(f"[0:v]split[a][b];[a]scale={W}:{H}:force_original_aspect_ratio=increase:flags=bicubic,crop={W}:{H},gblur=sigma=40,eq=brightness=-0.08:saturation=1.1[bg];"
        f"[b]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2,setsar=1[v]")
elif a.mode == "crop":
    cw = min(iw, int(ih * rw / rh)); ch = min(ih, int(iw * rh / rw))
    enc(f"crop={cw}:{ch}:({iw}-{cw})*{a.x}:({ih}-{ch})/2,scale={W}:{H}:flags=lanczos,setsar=1")
else:
    import cv2, numpy as np
    cw = min(iw, int(ih * rw / rh)); ch = min(ih, int(iw * rh / rw))
    det = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    cap = cv2.VideoCapture(a.i); fps = cap.get(cv2.CAP_PROP_FPS) or 30; step = max(1, int(fps / 4))
    xs, ys, ts, k, last, lasty = [], [], [], 0, iw / 2, ih / 2
    while True:
        ok = cap.grab()
        if not ok: break
        if k % step == 0:
            _, fr = cap.retrieve(); g = cv2.cvtColor(cv2.resize(fr, (iw//2, ih//2)), cv2.COLOR_BGR2GRAY)
            f = det.detectMultiScale(g, 1.15, 5, minSize=(30, 30))
            if len(f): x, y, w, h = max(f, key=lambda r: r[2]*r[3]); last = (x + w/2) * 2; lasty = (y + h*0.9) * 2  # голова чуть выше центра
            xs.append(last); ys.append(lasty); ts.append(k / fps)
        k += 1
    xs = np.convolve(np.pad(xs, 6, mode="edge"), np.ones(13)/13, "valid")  # сглаживание ~3 с
    ys = np.convolve(np.pad(ys, 6, mode="edge"), np.ones(13)/13, "valid")
    xs = np.clip(np.array(xs) - cw/2, 0, iw - cw); ys = np.clip(np.array(ys) - ch/2, 0, ih - ch); ts = np.array(ts)
    cap.release(); cap = cv2.VideoCapture(a.i)
    ff = subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","bgr24","-s",f"{W}x{H}","-r",str(fps),"-i","-","-i",a.i,
                           "-map","0:v","-map","1:a?","-c:v","libx264","-preset","slow","-crf",a.crf,"-pix_fmt","yuv420p",*color_tags(),
                           "-c:a","copy","-shortest","-movflags","+faststart",a.o], stdin=subprocess.PIPE)
    k = 0
    while True:
        ok, fr = cap.read()
        if not ok: break
        x = int(np.interp(k / fps, ts, xs)); y0 = int(np.interp(k / fps, ts, ys)); k += 1
        ff.stdin.write(cv2.resize(fr[y0:y0+ch, x:x+cw], (W, H), interpolation=cv2.INTER_LANCZOS4).tobytes())
    ff.stdin.close(); ff.wait()
print(f"{iw}x{ih} -> {W}x{H} ({a.mode}) -> {a.o}")
