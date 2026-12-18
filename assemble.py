"""Сборка видео по монтажному листу (JSON) — главный инструмент.
assemble.py edit.json out.mp4 [--preview]   (--preview: быстро и в 540p, для проверки)

Формат edit.json:
{
 "preset": "tiktok",                       // tiktok|reels|shorts|youtube|square|master
 "fit": "crop",                            // crop|blur|fit — как вписывать клипы чужих пропорций
 "clips": [
   {"src": "a.mp4", "in": 2.0, "out": 6.5, "speed": 1.0, "volume": 1.0, "zoom": 1.0},
   {"src": "photo.jpg", "dur": 3, "kenburns": "in"},                 // in|out|left|right
   {"src": "b.mp4", "in": 0, "out": 4, "transition": "fade", "tdur": 0.4, "mute": true}
 ],                                         // transition: fade|wipeleft|slideup|circleopen|dissolve|smoothleft|zoomin|... (xfade)
 "text": [ {"t": "3 инструмента", "start": 0.2, "end": 2.5, "y": 0.18, "size": 0.07, "color": "white", "box": true, "font": "Montserrat:Black"} ],
 "overlays": [ {"src": "logo.png", "start": 0, "end": 99, "x": 0.85, "y": 0.06, "w": 0.18, "opacity": 0.9} ],
 "music": {"src": "track.mp3", "volume": 0.25, "start": 0, "offset": 0, "duck": true, "fade_in": 0.5, "fade_out": 1.5},
 "sfx": [ {"src": "whoosh.mp3", "at": 4.4, "volume": 0.8, "in": 0.0, "dur": 1.5} ],  # in/dur — необязательная обрезка
 "voice": [ {"src": "vo.wav", "at": 0.5, "volume": 1.0} ],          // закадровый голос (tts.py); музыка приглушается и под него
 "captions": {"style": "reels", "color": "FFD400", "model": "medium", "lang": "ru"},    // или {"ass": "subs.ass"}
 "grade": "contrast=1.05:saturation=1.08", "lut": "film.cube", "sharpen": 0.35,
 "fade_in": 0.3, "fade_out": 0.5, "loudness": -14
}"""
import argparse, json, os, subprocess, tempfile, shutil, sys
from avlib import probe, PRESETS, color_tags, find_font
p = argparse.ArgumentParser(); p.add_argument("edit"); p.add_argument("o"); p.add_argument("--preview", action="store_true"); p.add_argument("--keep", action="store_true")
A = p.parse_args()
E = json.load(open(A.edit)); base = os.path.dirname(os.path.abspath(A.edit))
P = lambda s: s if os.path.isabs(s) else os.path.join(base, s)
W, H, FPS, VARGS, AB = PRESETS[E.get("preset", "tiktok")]
if W is None: W, H, FPS = E.get("width", 1920), E.get("height", 1080), E.get("fps", 30)
FPS = E.get("fps", FPS)
if A.preview: W, H = W // 2 - (W // 2) % 2, H // 2 - (H // 2) % 2
tmp = tempfile.mkdtemp(prefix="asm_"); fit = E.get("fit", "crop")
vo = E.get("voice", [])
if isinstance(vo, dict): vo = [vo]
def sh(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: print(r.stderr[-3000:], file=sys.stderr); raise SystemExit(f"ffmpeg error: {' '.join(cmd[:12])}...")
INTER = ["-c:v","libx264","-preset","ultrafast" if A.preview else "medium","-crf","20" if A.preview else "10","-pix_fmt","yuv420p","-c:a","pcm_s16le","-ar","48000","-ac","2"]
def fitf(iw, ih, mode):
    if mode == "blur":
        return (f"split[x][y];[x]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},gblur=sigma=40,eq=brightness=-0.08[bg];"
                f"[y]scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2")
    if mode == "fit": return f"scale={W}:{H}:force_original_aspect_ratio=decrease:flags=lanczos,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2"
    return f"scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H}"
# 1) нормализуем каждый клип: одинаковые размер, fps, звук
segs = []
for k, c in enumerate(E["clips"]):
    src = P(c["src"]); info = probe(src); out = f"{tmp}/c{k:03}.mov"
    sp = c.get("speed", 1.0); mode = c.get("fit", fit)
    if info.get("is_image") or c.get("dur") and not info["has_audio"] and info["duration"] < 0.1:
        d = c.get("dur", 3); n = int(d * FPS); kb = c.get("kenburns", "in")
        z = {"in": f"zoompan=z='min(1+0.12*on/{n},1.12)'", "out": f"zoompan=z='1.12-0.12*on/{n}'", "left": "zoompan=z=1.1:x='(iw-iw/zoom)*on/%d'" % n,
             "right": "zoompan=z=1.1:x='(iw-iw/zoom)*(1-on/%d)'" % n, "none": "zoompan=z=1"}[kb]
        z += (":x='iw/2-(iw/zoom/2)'" if kb in ("in","out","none") else "") + (":y='ih/2-(ih/zoom/2)'") + f":d={n}:s={W}x{H}:fps={FPS}"
        vf = f"scale={W*2}:{H*2}:force_original_aspect_ratio=increase:flags=lanczos,crop={W*2}:{H*2},{z},setsar=1,format=yuv420p"
        sh(["ffmpeg","-y","-loop","1","-i",src,"-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-t",str(d),"-filter_complex",f"[0:v]{vf}[v]","-map","[v]","-map","1:a",*INTER,out])
    else:
        ss, to = c.get("in", 0), c.get("out", info["duration"])
        vf = fitf(info["width"], info["height"], mode)
        if c.get("zoom", 1) != 1: zz = c["zoom"]; vf += f",scale=iw*{zz}:ih*{zz}:flags=lanczos,crop={W}:{H}"
        if c.get("grade"): vf += f",eq={c['grade']}"
        vf += f",setpts=(PTS-STARTPTS)/{sp},fps={FPS},setsar=1,format=yuv420p"
        vol = 0 if c.get("mute") else c.get("volume", 1.0)
        if info["has_audio"]:
            at = "".join(f",atempo={x}" for x in ([2.0] * int(sp >= 4) + [sp / (2 if sp >= 4 else 1)] if sp != 1 else []))
            fc = f"[0:v]{vf}[v];[0:a]asetpts=PTS-STARTPTS{at},volume={vol},aresample=48000,aformat=channel_layouts=stereo[a]"
            sh(["ffmpeg","-y","-ss",str(ss),"-to",str(to),"-i",src,"-filter_complex",fc,"-map","[v]","-map","[a]",*INTER,out])
        else:
            sh(["ffmpeg","-y","-ss",str(ss),"-to",str(to),"-i",src,"-f","lavfi","-i","anullsrc=r=48000:cl=stereo","-filter_complex",f"[0:v]{vf}[v]",
                "-map","[v]","-map","1:a","-shortest",*INTER,out])
    segs.append((out, probe(out)["duration"], c.get("transition"), c.get("tdur", 0.4)))
    print(f"  клип {k+1}/{len(E['clips'])}: {c['src']} -> {segs[-1][1]:.2f} с")
# 2) склейка с переходами (xfade / acrossfade)
inputs, fc, vlast, alast, t = [], [], "0:v", "0:a", segs[0][1]
for k, (f, d, tr, td) in enumerate(segs): inputs += ["-i", f]
for k in range(1, len(segs)):
    f, d, tr, td = segs[k]
    if tr:
        td = min(td, d / 2, segs[k-1][1] / 2); off = t - td
        fc.append(f"[{vlast}][{k}:v]xfade=transition={tr}:duration={td}:offset={off:.3f}[v{k}]")
        fc.append(f"[{alast}][{k}:a]acrossfade=d={td}:c1=tri:c2=tri[a{k}]"); t = off + d
    else:
        fc.append(f"[{vlast}][{alast}][{k}:v][{k}:a]concat=n=2:v=1:a=1[v{k}][a{k}]"); t += d
    vlast, alast = f"v{k}", f"a{k}"
joined = f"{tmp}/joined.mov"
if len(segs) > 1: sh(["ffmpeg","-y",*inputs,"-filter_complex",";".join(fc),"-map",f"[{vlast}]","-map",f"[{alast}]",*INTER,joined])
else: shutil.copy(segs[0][0], joined)
T = probe(joined)["duration"]; print(f"  склейка: {T:.2f} с")
# 3) графика, звук, финальный рендер
ins, vf, af = ["-i", joined], [], []
v = "[0:v]"
if E.get("lut"): vf.append(f"{v}lut3d=file='{P(E['lut'])}'[vl]"); v = "[vl]"
if E.get("grade"): vf.append(f"{v}eq={E['grade']}[vg]"); v = "[vg]"
for j, o in enumerate(E.get("overlays", [])):
    ins += ["-loop","1","-i",P(o["src"])] if os.path.splitext(o["src"])[1].lower() in (".png",".jpg",".jpeg",".webp") else ["-i", P(o["src"])]
    n = sum(1 for x in ins if x == "-i") - 1
    ow = int(W * o.get("w", 0.2)); op = o.get("opacity", 1.0)
    vf.append(f"[{n}:v]scale={ow}:-1:flags=lanczos,format=rgba,colorchannelmixer=aa={op}[ov{j}]")
    vf.append(f"{v}[ov{j}]overlay=x='{o.get('x',0.5)}*W-w/2':y='{o.get('y',0.5)}*H-h/2':enable='between(t,{o.get('start',0)},{o.get('end',T)})':shortest=1[vo{j}]"); v = f"[vo{j}]"
for j, tx in enumerate(E.get("text", [])):
    fn, wt = (tx.get("font", "Montserrat:Black") + ":Bold").split(":")[:2]; ff = find_font(fn, wt)
    txtfile = f"{tmp}/t{j}.txt"; open(txtfile, "w").write(tx["t"])
    s, e = tx.get("start", 0), tx.get("end", T); fd = tx.get("fade", 0.2)
    alpha = f"if(lt(t,{s+fd}),(t-{s})/{fd},if(gt(t,{e-fd}),({e}-t)/{fd},1))"
    box = f":box=1:boxcolor={tx.get('boxcolor','black@0.55')}:boxborderw={int(H*0.012)}" if tx.get("box") else ""
    vf.append(f"{v}drawtext=fontfile='{ff}':textfile='{txtfile}':fontsize={int(H*tx.get('size',0.06))}:fontcolor={tx.get('color','white')}"
              f":borderw={0 if tx.get('box') else max(2,int(H*0.003))}:bordercolor=black@0.85{box}:x=(w-tw)/2+{tx.get('dx',0)}*w:y={tx.get('y',0.15)}*h-th/2"
              f":alpha='{alpha}':enable='between(t,{s},{e})':line_spacing={int(H*0.008)}[vt{j}]"); v = f"[vt{j}]"
cap = E.get("captions")
if cap:
    ass = P(cap["ass"]) if cap.get("ass") else f"{tmp}/subs.ass"
    if not cap.get("ass"):
        args = ["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "captions.py"), joined, "--ass-only", ass, "--style", cap.get("style","reels"),
                "--color", cap.get("color","FFD400"), "--pos", str(cap.get("pos", 0.70)), "--max-words", str(cap.get("max_words", 3))]
        if not cap.get("words") and vo:  # субтитры по озвучке: расшифровать голос и сдвинуть на его время
            wj = f"{tmp}/voice_words.json"; allw = []
            for j, v_ in enumerate(vo):
                subprocess.run(["python3", os.path.join(os.path.dirname(os.path.abspath(__file__)), "transcribe.py"), P(v_["src"]), "--json", f"{tmp}/vw{j}.json",
                                "--model", cap.get("model","medium")] + (["--lang", cap["lang"]] if cap.get("lang") else []) + (["--prompt", cap["prompt"]] if cap.get("prompt") else []),
                               check=True, capture_output=True)
                allw += [{"w": w["w"], "s": w["s"] + v_.get("at", 0), "e": w["e"] + v_.get("at", 0)} for w in json.load(open(f"{tmp}/vw{j}.json"))["words"]]
            json.dump({"words": allw}, open(wj, "w"), ensure_ascii=False); cap["words"] = wj
        if cap.get("words"): args += ["--words", P(cap["words"])]
        else: args += ["--model", cap.get("model","medium")] + (["--lang", cap["lang"]] if cap.get("lang") else []) + (["--prompt", cap["prompt"]] if cap.get("prompt") else [])
        if cap.get("upper"): args.append("--upper")
        if cap.get("font"): args += ["--font", cap["font"]]
        subprocess.run(args, check=True)
    vf.append(f"{v}subtitles=filename='{ass}':fontsdir=/usr/share/fonts[vs]"); v = "[vs]"
if E.get("sharpen"): vf.append(f"{v}unsharp=5:5:{E['sharpen']}:5:5:0[vsh]"); v = "[vsh]"
fi, fo = E.get("fade_in", 0), E.get("fade_out", 0)
fades = (f",fade=t=in:st=0:d={fi}" if fi else "") + (f",fade=t=out:st={T-fo:.3f}:d={fo}" if fo else "")
vf.append(f"{v}format=yuv420p{fades},setsar=1[vout]")
# звук: дорожка клипов + музыка (с приглушением под голос) + эффекты
nin = sum(1 for x in ins if x == "-i")
main = "[0:a]"
if vo:
    labs = ["[0:a]"]
    for j, v_ in enumerate(vo):
        ins += ["-i", P(v_["src"])]; ms = int(v_.get("at", 0) * 1000)
        af.append(f"[{nin}:a]aresample=48000,aformat=channel_layouts=stereo,volume={v_.get('volume',1.0)},adelay={ms}|{ms}[vo{j}]"); labs.append(f"[vo{j}]"); nin += 1
    af.append(f"{''.join(labs)}amix=inputs={len(labs)}:duration=first:normalize=0[main]"); main = "[main]"
amix = [main]; af.append(f"{main}asplit=2[voice][vkey]") if E.get("music", {}).get("duck") else None
if E.get("music", {}).get("duck"): amix = ["[voice]"]
m = E.get("music")
if m:
    ins += ["-stream_loop","-1","-i",P(m["src"])]; mi = nin; nin += 1
    mf = f"[{mi}:a]atrim=start={m.get('offset',0)},asetpts=PTS-STARTPTS,volume={m.get('volume',0.25)},aresample=48000,aformat=channel_layouts=stereo"
    mf += f",adelay={int(m.get('start',0)*1000)}|{int(m.get('start',0)*1000)},atrim=0:{T:.3f}"
    mf += f",afade=t=in:st={m.get('start',0)}:d={m.get('fade_in',0.5)},afade=t=out:st={max(0,T-m.get('fade_out',1.5)):.3f}:d={m.get('fade_out',1.5)}"
    if m.get("duck"):
        af.append(mf + "[mraw]"); af.append("[mraw][vkey]sidechaincompress=threshold=0.03:ratio=8:attack=20:release=400:makeup=1[mus]")
    else: af.append(mf + "[mus]")
    amix.append("[mus]")
for j, s in enumerate(E.get("sfx", [])):
    ins += ["-i", P(s["src"])]; ms = int(s["at"] * 1000)
    tr = ""
    if s.get("in") or s.get("dur"):
        tr = f"atrim=start={s.get('in',0)}" + (f":duration={s['dur']}" if s.get("dur") else "") + ",asetpts=PTS-STARTPTS,"
        if s.get("dur"): tr += f"afade=t=out:st={max(0,s['dur']-0.15):.3f}:d=0.15,"
    af.append(f"[{nin}:a]{tr}aresample=48000,aformat=channel_layouts=stereo,volume={s.get('volume',0.8)},adelay={ms}|{ms}[s{j}]"); amix.append(f"[s{j}]"); nin += 1
af.append(f"{''.join(amix)}amix=inputs={len(amix)}:duration=first:normalize=0,alimiter=limit=0.95[amx]")
lu = E.get("loudness", -14)
afade = (f",afade=t=in:st=0:d={fi}" if fi else "") + (f",afade=t=out:st={T-fo:.3f}:d={fo}" if fo else "")
af.append(f"[amx]loudnorm=I={lu}:TP=-1.5:LRA=11{afade},aresample=48000,alimiter=limit=0.84:level=0:attack=2:release=50[aout]")
vcodec = VARGS if not A.preview else ["-c:v","libx264","-preset","veryfast","-crf","23"]
pix = [] if "-pix_fmt" in vcodec else ["-pix_fmt","yuv420p"]
aud = ["-c:a","pcm_s24le"] if E.get("preset") == "master" else ["-c:a","aac","-b:a",AB or "320k","-ar","48000"]
graph = ";".join(vf + af)
open(f"{tmp}/graph.txt","w").write(graph)
sh(["ffmpeg","-y",*ins,"-filter_complex_script",f"{tmp}/graph.txt","-map","[vout]","-map","[aout]","-t",f"{T:.3f}",*vcodec,*pix,"-g",str(int(FPS*2)),
    *color_tags(),*aud,"-movflags","+faststart",A.o])
o = probe(A.o)
print(f"ГОТОВО -> {A.o}: {o['width']}x{o['height']} {o['fps']}fps, {o['duration']:.2f} с, {o['size_mb']:.1f} МБ")
if not A.keep: shutil.rmtree(tmp, ignore_errors=True)
else: print("временные файлы:", tmp)
