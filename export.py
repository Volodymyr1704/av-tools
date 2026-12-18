"""Финальный экспорт в лучшем качестве под площадку.
export.py in.mp4 out.mp4 --preset tiktok|reels|shorts|youtube|youtube4k|square|master|web
  [--fps 60] [--sharpen 0.4] [--lut file.cube] [--grade contrast=1.05:saturation=1.1] [--denoise] [--stabilize]
  [--loudnorm] [--interp]  (--interp: плавное повышение fps интерполяцией, медленно)
Масштаб lanczos, цвет BT.709, 4:2:0, faststart, звук AAC 48 кГц."""
import argparse, subprocess, os
from avlib import probe, PRESETS, color_tags
p = argparse.ArgumentParser(); p.add_argument("i"); p.add_argument("o"); p.add_argument("--preset", default="tiktok", choices=list(PRESETS))
p.add_argument("--fps", type=float); p.add_argument("--sharpen", type=float, default=0); p.add_argument("--lut"); p.add_argument("--grade")
p.add_argument("--denoise", action="store_true"); p.add_argument("--stabilize", action="store_true"); p.add_argument("--loudnorm", action="store_true")
p.add_argument("--interp", action="store_true"); p.add_argument("--fill", choices=["blur","crop","fit"], default="crop", help="если пропорции не совпадают")
a = p.parse_args()
info = probe(a.i); W, H, FPS, vargs, ab = PRESETS[a.preset]
FPS = a.fps or FPS; vf = []
if a.stabilize: vf.append("deshake=rx=32:ry=32")
if a.denoise: vf.append("hqdn3d=1.5:1.5:6:6")
if W:
    iw, ih = info["width"], info["height"]
    if abs(iw/ih - W/H) > 0.01 and a.fill == "fit":
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2")
    elif abs(iw/ih - W/H) > 0.01 and a.fill == "blur":
        vf.append(f"split[x][y];[x]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=40[bg];[y]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    else:
        vf.append(f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos+accurate_rnd+full_chroma_int,crop={W}:{H}")
if a.lut: vf.append(f"lut3d=file='{a.lut}'")
if a.grade: vf.append(f"eq={a.grade}")
if a.sharpen: vf.append(f"unsharp=5:5:{a.sharpen}:5:5:0")
if FPS and info.get("fps") and abs(info["fps"] - FPS) > 0.01:
    vf.append(f"minterpolate=fps={FPS}:mi_mode=mci:mc_mode=aobmc:vsbmc=1" if a.interp and FPS > info["fps"] else f"fps={FPS}")
vf.append("setsar=1")
pix = [] if "-pix_fmt" in vargs else ["-pix_fmt", "yuv420p"]
if "libx265" in vargs: pix = ["-pix_fmt", "yuv420p10le"]
af = []
if info["has_audio"]:
    if a.loudnorm: af = ["-af", "loudnorm=I=-14:TP=-1:LRA=11,aresample=48000"]
    aud = ["-c:a","pcm_s24le"] if a.preset == "master" else (["-c:a","libopus","-b:a",ab] if a.preset == "web" else ["-c:a","aac","-b:a",ab,"-ar","48000"])
else: aud = ["-an"]
g = ["-g", str(int((FPS or info.get('fps') or 30) * 2))] if "-g" not in vargs and "prores" not in " ".join(vargs) else []
mov = ["-movflags","+faststart"] if a.o.endswith((".mp4",".mov",".m4v")) else []
cmd = ["ffmpeg","-v","error","-stats","-y","-i",a.i,"-filter_complex" if "[" in ",".join(vf) else "-vf",",".join(vf),*vargs,*pix,*g,*color_tags(),*af,*aud,*mov,a.o]
subprocess.run(cmd, check=True)
o = probe(a.o)
print(f"-> {a.o}: {o['width']}x{o['height']} {o['fps']}fps {o['vcodec']}, {o['duration']:.2f} с, {o['size_mb']:.1f} МБ, {o['bitrate_kbps']} кбит/с")
