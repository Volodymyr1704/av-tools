"""Общие функции для av-tools."""
import json, subprocess, shlex, os, sys

FONT_DIRS = ["/usr/share/fonts"]
PRESETS = {
    # name: (w, h, fps, vcodec args, audio bitrate)
    "tiktok":  (1080, 1920, 30, ["-c:v","libx264","-profile:v","high","-level","4.2","-preset","slow","-crf","17","-maxrate","25M","-bufsize","50M"], "320k"),
    "reels":   (1080, 1920, 30, ["-c:v","libx264","-profile:v","high","-level","4.2","-preset","slow","-crf","17","-maxrate","25M","-bufsize","50M"], "320k"),
    "shorts":  (1080, 1920, 60, ["-c:v","libx264","-profile:v","high","-level","4.2","-preset","slow","-crf","17","-maxrate","35M","-bufsize","70M"], "320k"),
    "youtube": (1920, 1080, 30, ["-c:v","libx264","-profile:v","high","-level","4.2","-preset","slow","-crf","16","-bf","2","-g","15"], "384k"),
    "youtube4k": (3840, 2160, 30, ["-c:v","libx265","-preset","slow","-crf","18","-tag:v","hvc1"], "384k"),
    "square":  (1080, 1080, 30, ["-c:v","libx264","-profile:v","high","-preset","slow","-crf","17"], "320k"),
    "master":  (None, None, None, ["-c:v","prores_ks","-profile:v","3","-vendor","apl0","-pix_fmt","yuv422p10le"], None),
    "web":     (None, None, None, ["-c:v","libsvtav1","-preset","5","-crf","30"], "192k"),
}

def run(cmd, quiet=True, check=True):
    if not quiet: print("$", " ".join(shlex.quote(c) for c in cmd), file=sys.stderr)
    return subprocess.run(cmd, check=check, capture_output=quiet, text=True)

def probe(path):
    out = subprocess.check_output(["ffprobe","-v","error","-print_format","json","-show_format","-show_streams",path])
    j = json.loads(out); v = next((s for s in j["streams"] if s["codec_type"]=="video"), None)
    a = next((s for s in j["streams"] if s["codec_type"]=="audio"), None)
    info = {"path": path, "duration": float(j["format"].get("duration", 0)), "size_mb": int(j["format"].get("size",0))/1e6,
            "bitrate_kbps": int(j["format"].get("bit_rate",0))//1000, "has_audio": a is not None, "has_video": v is not None}
    if v:
        w, h = v.get("width"), v.get("height")
        rot = 0
        for sd in v.get("side_data_list", []) or []:
            if "rotation" in sd: rot = int(sd["rotation"])
        rot = int(v.get("tags", {}).get("rotate", rot))
        if abs(rot) in (90, 270): w, h = h, w
        num, den = map(int, v.get("avg_frame_rate","0/1").split("/")) if v.get("avg_frame_rate","0/0") != "0/0" else map(int, v["r_frame_rate"].split("/"))
        is_image = v.get("codec_name") in ("png","mjpeg","webp","bmp","tiff") and info["duration"] < 0.1
        info.update(width=w, height=h, fps=round(num/den, 3) if den else 0, vcodec=v.get("codec_name"), pix_fmt=v.get("pix_fmt"),
                    color=v.get("color_transfer"), rotation=rot, is_image=is_image or v.get("codec_name") in ("png","webp","bmp","tiff"))
    if a: info.update(acodec=a.get("codec_name"), sample_rate=int(a.get("sample_rate",0)), channels=a.get("channels"))
    return info

def loudness(path):
    r = subprocess.run(["ffmpeg","-hide_banner","-nostats","-i",path,"-vn","-af","loudnorm=I=-14:TP=-1:LRA=11:print_format=json","-f","null","-"], capture_output=True, text=True)
    t = r.stderr; s = t.rfind("{")
    return json.loads(t[s:t.rfind("}")+1]) if s >= 0 else None

def find_font(name="Montserrat", weight="Black"):
    q = subprocess.run(["fc-match","-f","%{file}",f"{name}:style={weight}"], capture_output=True, text=True).stdout
    return q or None

def ts_ass(s):
    h = int(s//3600); m = int(s%3600//60); sec = s%60
    return f"{h}:{m:02}:{sec:05.2f}"

def ts_srt(s):
    return f"{int(s//3600):02}:{int(s%3600//60):02}:{int(s%60):02},{int(round(s*1000))%1000:03}"

def color_tags():
    return ["-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-color_range","tv"]
