"""Моушн-графика с нуля: HTML/CSS-анимация -> видео (кадр за кадром, без пропусков).
motion.py scene.html out.mp4 [--dur 8] [--fps 30] [--size 1080x1920] [--alpha]
Пишешь сцену на HTML/CSS (@keyframes, animation-delay, шрифты Montserrat/Inter, эмодзи),
скрипт ставит все анимации на паузу и выставляет время каждого кадра точно.
--alpha: прозрачный фон -> ProRes 4444 .mov (для наложения через assemble.py overlays)."""
import argparse, os, subprocess, tempfile, shutil
p = argparse.ArgumentParser(); p.add_argument("html"); p.add_argument("o"); p.add_argument("--dur", type=float, default=8); p.add_argument("--fps", type=int, default=30)
p.add_argument("--size", default="1080x1920"); p.add_argument("--alpha", action="store_true"); a = p.parse_args()
W, H = map(int, a.size.split("x")); tmp = tempfile.mkdtemp(prefix="mg_")
js = f"""const {{ chromium }} = require('playwright');
(async () => {{
  const b = await chromium.launch(); const p = await b.newPage({{ viewport: {{ width: {W}, height: {H} }} }});
  await p.goto('file://{os.path.abspath(a.html)}'); await p.evaluate(() => document.fonts.ready); await p.waitForTimeout(300);
  const n = Math.round({a.dur} * {a.fps});
  for (let i = 0; i < n; i++) {{
    await p.evaluate(t => {{ document.getAnimations().forEach(x => {{ x.pause(); x.currentTime = t; }}); if (window.seek) window.seek(t / 1000); }}, i * 1000 / {a.fps});
    await p.screenshot({{ path: `{tmp}/f${{String(i).padStart(5, '0')}}.png`, omitBackground: {str(a.alpha).lower()} }});
  }}
  await b.close();
}})();"""
open(f"{tmp}/r.js", "w").write(js)
subprocess.run(["node", f"{tmp}/r.js"], check=True)
enc = ["-c:v","prores_ks","-profile:v","4444","-pix_fmt","yuva444p10le"] if a.alpha else ["-c:v","libx264","-preset","slow","-crf","14","-pix_fmt","yuv420p",
       "-colorspace","bt709","-color_primaries","bt709","-color_trc","bt709","-movflags","+faststart"]
subprocess.run(["ffmpeg","-v","error","-y","-framerate",str(a.fps),"-i",f"{tmp}/f%05d.png",*enc,a.o], check=True)
shutil.rmtree(tmp); print(f"-> {a.o}: {W}x{H}, {a.dur} с, {a.fps} fps" + (" (с прозрачностью)" if a.alpha else ""))
print("Совет: для JS-анимаций (canvas, счётчики) определи window.seek = t => {...} — он вызывается на каждом кадре.")
