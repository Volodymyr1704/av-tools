"""Озвучка текста (закадровый голос). Движки: omni (OmniVoice — живой голос, клон, дизайн голоса), silero (быстрый, офлайн), edge.
Голоса omni: narrator2 (★ по умолчанию — выбор пользователя, живая интонация, 128 Гц), narrator (самый чистый), deep (низкий, 105 Гц), lively (энергичный)
  --clone ref.wav [--ref-text "..."]  — клон любого голоса по записи 3-10 с (ТОЛЬКО с согласия владельца голоса!)
  --design "male, middle-aged, very low pitch" — новый голос по описанию (gender/age/pitch, англ.)
  --save-voice name — сохранить клон/дизайн как голос в voices/name.pt
Скорость omni на CPU: ~5 с генерации на 1 с речи (--fast: вдвое быстрее, чуть хуже).
tts.py "Текст" out.wav [--voice dmitry|svetlana|ostap|polina|guy|jenny|...] [--rate +10%] [--pitch +0Hz] [--engine edge|silero]
tts.py script.txt out.wav ...        (текст из файла; пустая строка = пауза)
tts.py --list [ru|uk|en]             (все голоса edge)
Пишет out.wav (48 кГц) + out.words.json (тайминг слов для субтитров, если движок отдаёт).
Silero: латиница читается по словарю LEX (Claude→Клод) или транслитом; ударение: «+» перед гласной (зам+ок).
Голос сразу чистится и выводится на −16 LUFS, готов к assemble.py (как клип-аудио или music/sfx)."""
import argparse, asyncio, json, os, subprocess, sys, tempfile
VOICES = {"dmitry": "ru-RU-DmitryNeural", "svetlana": "ru-RU-SvetlanaNeural", "ostap": "uk-UA-OstapNeural", "polina": "uk-UA-PolinaNeural",
          "guy": "en-US-GuyNeural", "jenny": "en-US-JennyNeural", "andrew": "en-US-AndrewMultilingualNeural", "ava": "en-US-AvaMultilingualNeural"}
SILERO = {"ru": ("ru", "v4_ru", ["aidar", "baya", "kseniya", "xenia", "eugene"]), "uk": ("ua", "v4_ua", ["mykyta"])}
p = argparse.ArgumentParser(); p.add_argument("text", nargs="?"); p.add_argument("o", nargs="?"); p.add_argument("--voice", default="narrator2")
p.add_argument("--clone"); p.add_argument("--ref-text"); p.add_argument("--design"); p.add_argument("--save-voice"); p.add_argument("--fast", action="store_true")
p.add_argument("--speed", type=float, default=1.0, help="omni: скорость речи")
p.add_argument("--rate", default="+0%"); p.add_argument("--pitch", default="+0Hz"); p.add_argument("--engine", default="auto", choices=["auto","omni","silero","edge"])
p.add_argument("--list", nargs="?", const="ru"); p.add_argument("--tempo", default="medium", help="silero: x-slow|slow|medium|fast|x-fast"); p.add_argument("--tone", default="medium", help="silero: x-low|low|medium|high|x-high"); p.add_argument("--lufs", type=float, default=-16)
a = p.parse_args()
if a.list:
    import edge_tts
    vs = asyncio.run(edge_tts.list_voices())
    for v in vs:
        if v["Locale"].lower().startswith(a.list): print(f"{v['ShortName']:40} {v['Gender']}")
    raise SystemExit
text = open(a.text).read() if os.path.isfile(a.text) else a.text
tmp = tempfile.mkdtemp(); raw = f"{tmp}/raw"; words = []
def edge():
    import edge_tts
    voice = VOICES.get(a.voice, a.voice)
    async def go():
        c = edge_tts.Communicate(text, voice, rate=a.rate, pitch=a.pitch, boundary="WordBoundary")
        with open(raw + ".mp3", "wb") as f:
            async for ch in c.stream():
                if ch["type"] == "audio": f.write(ch["data"])
                elif ch["type"] == "WordBoundary":
                    s = ch["offset"] / 1e7; words.append({"w": ch["text"], "s": round(s, 3), "e": round(s + ch["duration"] / 1e7, 3)})
    asyncio.run(go()); return raw + ".mp3"
LEX = {"claude": "Клод", "tiktok": "тик-ток", "youtube": "ютуб", "reels": "рилс", "shorts": "шортс", "instagram": "инстаграм", "telegram": "телеграм",
       "ai": "эй-ай", "api": "эй-пи-ай", "gpt": "джи-пи-ти", "chatgpt": "чат джи-пи-ти", "openai": "оупен-эй-ай", "anthropic": "энтропик", "python": "пайтон",
       "github": "гитхаб", "google": "гугл", "apple": "эпл", "iphone": "айфон", "android": "андроид", "whisper": "виспер", "openverse": "оупенверс",
       "freesound": "фрисаунд", "sfx": "эс-эф-икс", "pixabay": "пиксабей", "panns": "пэнс", "code": "код", "ok": "окей", "wow": "вау", "lofi": "лоу-фай"}
def translit(t):
    import re
    def word(m):
        w = m.group(0); lw = w.lower()
        if lw in LEX: return LEX[lw]
        if w.isupper() and len(w) <= 4:  # аббревиатура по буквам
            L = dict(a="эй",b="би",c="си",d="ди",e="и",f="эф",g="джи",h="эйч",i="ай",j="джей",k="кей",l="эл",m="эм",n="эн",o="оу",p="пи",q="кью",r="ар",s="эс",t="ти",u="ю",v="ви",w="дабл-ю",x="икс",y="уай",z="зед")
            return "-".join(L[c] for c in lw)
        r = lw
        for a_, b_ in [("sh","ш"),("ch","ч"),("th","т"),("ph","ф"),("oo","у"),("ee","и"),("ea","и"),("ou","ау"),("ck","к"),("qu","кв"),("x","кс"),("w","у"),("y","й")]: r = r.replace(a_, b_)
        T = dict(a="а",b="б",c="к",d="д",e="е",f="ф",g="г",h="х",i="и",j="дж",k="к",l="л",m="м",n="н",o="о",p="п",q="к",r="р",s="с",t="т",u="у",v="в",z="з")
        return "".join(T.get(c, c) for c in r)
    t = re.sub(r"[A-Za-z]+", word, t)
    for k_, v_ in {"%": " процентов", "&": " и ", "+": " плюс ", "№": "номер "}.items(): t = t.replace(k_, v_)
    return t
def silero():
    import torch
    lang = "uk" if a.voice in ("ostap", "polina", "mykyta") or "uk-" in a.voice else "ru"
    code, model_id, spk = SILERO[lang]
    path = os.path.expanduser(f"~/.cache/silero/{model_id}.pt"); os.makedirs(os.path.dirname(path), exist_ok=True)
    if not os.path.exists(path): torch.hub.download_url_to_file(f"https://models.silero.ai/models/tts/{code}/{model_id}.pt", path)
    m = torch.package.PackageImporter(path).load_pickle("tts_models", "model")
    speaker = {"dmitry": "aidar", "svetlana": "xenia", "ostap": "mykyta", "polina": "mykyta"}.get(a.voice, a.voice if a.voice in spk else spk[0])
    import numpy as np, wave
    chunks = [t for t in text.replace("\n\n", "\n<pause>\n").split("\n") if t.strip()]
    out = []
    for t in chunks:
        if t.strip() == "<pause>": out.append(np.zeros(int(48000 * 0.5), np.float32)); continue
        for part in [t[i:i+900] for i in range(0, len(t), 900)]:
            ss = f'<speak><prosody rate="{a.tempo}" pitch="{a.tone}">{translit(part).replace("&"," и ").replace("<","").replace(">","")}</prosody></speak>'
            out.append(m.apply_tts(ssml_text=ss, speaker=speaker, sample_rate=48000, put_accent=True, put_yo=True).numpy())
            out.append(np.zeros(int(48000 * 0.18), np.float32))  # дыхание между фразами
    au = np.concatenate(out); w = wave.open(raw + ".wav", "wb"); w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes((np.clip(au, -1, 1) * 32767).astype("<i2").tobytes()); w.close(); return raw + ".wav"
VDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "voices")
def omni():
    os.environ.setdefault("HF_HUB_DISABLE_PROGRESS_BARS", "1")
    import torch, numpy as np, soundfile as sf, re
    from omnivoice import OmniVoice, VoiceClonePrompt
    g = torch.cuda.is_available(); m = OmniVoice.from_pretrained("k2-fsa/OmniVoice", device_map="cuda" if g else "cpu", dtype=torch.float16 if g else torch.float32)
    kw = {}
    if a.clone: kw["voice_clone_prompt"] = m.create_voice_clone_prompt(ref_audio=a.clone, ref_text=a.ref_text)
    elif a.design: kw["instruct"] = a.design
    else:
        vp = a.voice if os.path.isfile(a.voice) else os.path.join(VDIR, f"{a.voice}.pt")
        if not os.path.exists(vp): raise RuntimeError(f"нет голоса {a.voice} (есть: {', '.join(f[:-3] for f in os.listdir(VDIR))})")
        kw["voice_clone_prompt"] = VoiceClonePrompt.load(vp)
    # длинный текст — по абзацам/предложениям (стабильнее), с паузами
    paras = [p_ for p_ in re.split(r"\n\s*\n", text) if p_.strip()]
    out = []
    for pi, para in enumerate(paras):
        sents = re.split(r"(?<=[.!?…])\s+", para.strip()); chunk = ""
        chunks = []
        for s_ in sents:
            if len(chunk) + len(s_) > 260 and chunk: chunks.append(chunk); chunk = s_
            else: chunk = (chunk + " " + s_).strip()
        if chunk: chunks.append(chunk)
        for c in chunks:
            if a.design and not a.clone and "voice_clone_prompt" not in kw: torch.manual_seed(1234)
            au = m.generate(text=c, num_step=16 if a.fast else 32, speed=a.speed, **kw)[0]
            out.append(au); out.append(np.zeros(int(24000 * 0.15), np.float32))
            if a.design and a.save_voice and "voice_clone_prompt" not in kw:  # закрепить спроектированный голос по первому куску
                sf.write(f"{tmp}/ref.wav", au, 24000); kw = {"voice_clone_prompt": m.create_voice_clone_prompt(ref_audio=f"{tmp}/ref.wav", ref_text=c)}
        if pi < len(paras) - 1: out.append(np.zeros(int(24000 * 0.45), np.float32))
    if a.save_voice and "voice_clone_prompt" in kw:
        os.makedirs(VDIR, exist_ok=True); kw["voice_clone_prompt"].save(os.path.join(VDIR, f"{a.save_voice}.pt")); print("голос сохранён:", a.save_voice)
    sf.write(raw + ".wav", np.concatenate(out), 24000); return raw + ".wav"
src = None
order = ["omni", "silero", "edge"]
if a.voice in ("aidar","baya","kseniya","xenia","eugene","mykyta") and not (a.clone or a.design): order = ["silero"]
for eng in (order if a.engine == "auto" else [a.engine]):
    try: src = {"edge": edge, "silero": silero, "omni": omni}[eng](); used = eng; break
    except Exception as e:
        if a.engine != "auto": raise
        print(f"[{eng} недоступен: {str(e)[:120]} — пробую дальше]", file=sys.stderr)
if not src: raise SystemExit("озвучка не удалась")
# мастеринг голоса: срез низа, лёгкая компрессия, присутствие, громкость
# omni и так чистый: лёгкая обработка; silero — «рассказчик»: подобрано по замерам Praat (HNR↑, shimmer↓) — тёплый низ, без резкости и шипящих
af = ("highpass=f=70,afftdn=nr=8:nf=-45,lowpass=f=9500,equalizer=f=140:t=q:w=0.8:g=2.5,equalizer=f=320:t=q:w=1.2:g=-1.5,"
      "equalizer=f=2800:t=q:w=1.2:g=1,equalizer=f=5500:t=q:w=1.5:g=-3.5,deesser=i=0.4:f=0.5,acompressor=threshold=-22dB:ratio=1.8:attack=15:release=200:knee=6,"
      f"loudnorm=I={a.lufs}:TP=-1.5:LRA=9,aresample=48000")
if used == "omni": af = f"highpass=f=60,deesser=i=0.3:f=0.5,equalizer=f=150:t=q:w=0.8:g=1,loudnorm=I={a.lufs}:TP=-1.5:LRA=9,aresample=48000"
subprocess.run(["ffmpeg","-v","error","-y","-i",src,"-af",af,"-ac","2","-c:a","pcm_s24le",a.o], check=True)
if words: json.dump({"words": words}, open(os.path.splitext(a.o)[0] + ".words.json", "w"), ensure_ascii=False, indent=1)
d = float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","csv=p=0",a.o]))
print(f"-> {a.o}: {d:.2f} с, движок {used}, голос {a.voice}" + (f", слов с таймингом: {len(words)}" if words else ""))
