# Видео-набор av-tools (/opt/av-tools) — используй для ЛЮБОЙ работы с видео/аудио
Запуск: `python3 /opt/av-tools/<скрипт>.py -h`. Все скрипты печатают итог; ffmpeg 6.1, x264/x265/AV1/ProRes, libass.

## Глаза и уши (анализ — ВСЕГДА перед монтажом)
- probe.py — паспорт файла + громкость LUFS
- storyboard.py video [--every 2 | --scenes] — лист кадров с таймкодами → смотри его через Read
- transcribe.py video --lang ru --json words.json [--model medium] [--prompt "имена, термины"] — речь с таймингом слов
- listen.py video — что звучит (PANNs, 527 классов); beats.py music — темп, биты, сильные доли
- voice_check.py a.wav — замер чистоты голоса (HNR, jitter, shimmer, интонация) — для выбора и проверки озвучки
- ocr.py video — текст в кадре; cues.py video — где просится звук (смены сцен)

## Монтаж
- tts.py "текст" vo.wav — ОЗВУЧКА. По умолчанию OmniVoice, голос narrator2 (★ ЛЮБИМЫЙ ГОЛОС ПОЛЬЗОВАТЕЛЯ — живой мужской рассказчик). Другие: narrator (чище, ровнее), deep, lively; --design "male, ..."; --clone ref.wav (только с согласия!); --engine silero --voice aidar — быстро. CPU: ~5 с на 1 с речи. В assemble: "voice":[{"src":"vo.wav","at":0.3}]
- motion.py scene.html out.mp4 [--dur 8] [--alpha] — моушн-графика С НУЛЯ из HTML/CSS-анимации (титры, карточки, интерфейсы, инфографика)
- ПЕРСОНАЖ «Доктор Безумов» (маскот канала): /opt/av-tools/characters/doctor/ — doctor.svg.part (молодой безумный учёный, тёмные волосы с седой прядью, гогглы, руки скрещены — «серьёзно рассказывает»; БЕЗ колбы и жестов пальцами) + doctor.js (Doctor.update(t,{v,laugh,x,y,s,look}) — рот по голосу, моргание, смех). Голос доктора — deep. КОСТЮМ ПОД ТЕМУ каждый раз (characters/doctor/costume.py: dress("knight") — мечи/средневековье; новые — costumes/*.json). Подача — как медицина: что происходит с телом по шагам + как помочь себе. lipsync.py vo.wav env.json — огибающая голоса по кадрам для рта. Готовый пример ролика: characters/doctor/example/ (scene.tpl.html + build.py)
- assemble.py edit.json out.mp4 [--preview] — сборка по монтажному листу (формат в `-h`): клипы, переходы xfade,
  фото с Ken Burns, титры, логотип, музыка с ducking под голос, SFX, субтитры, грейд, финальная громкость
- jumpcut.py — вырезать паузы; reframe.py — 16:9↔9:16 (blur/crop/face); captions.py — субтитры Reels-стиля
- sfx_find.py "query" [--music] [--commercial] --get N — звуки/музыка (Freesound → Openverse), пишет CREDITS.txt
- sfx_place.py in out snd@сек|@fКАДР[:громкость] — звук точно в кадр
- audio.py in out --voice [--denoise 10] — чистка голоса + 2-проходная нормализация −14 LUFS / −1 dBTP
- export.py in out --preset tiktok|reels|shorts|youtube|youtube4k|square|master|web — финальный экспорт

## Порядок профессиональной работы
1. Анализ: probe → storyboard (посмотреть!) → transcribe → listen/beats.
2. План: написать edit.json; склейки на сильные доли музыки (beats.py), SFX на смены сцен (cues.py).
3. Превью: assemble --preview → storyboard превью → проверить глазами → поправить.
4. Финал: assemble без --preview → qc.py out.mp4 --preset … → исправить всё ⚠️.
5. Отдать файл пользователю + список источников музыки/звуков (CREDITS.txt), предупредить про лицензии NC.

## Стандарты качества
- Вертикаль 1080x1920, 30 fps (60 для динамики), H.264 High CRF 16-18 preset slow, yuv420p, BT.709, faststart
- Звук: AAC 320k 48 кГц, −14 LUFS, true peak ≤ −1 dBTP; голос всегда разборчив, музыка под голосом −18…−25 дБ (duck)
- Субтитры: в безопасной зоне (не ниже 80% и не выше 12% высоты — там интерфейс TikTok/Reels), 1-3 слова, контур
- Первая секунда — хук: движение/титр сразу, без чёрного кадра. Без зависших кадров и пустой тишины.
- Промежуточные файлы — почти без потерь (CRF ≤ 10 / ProRes), сжимать только один раз в конце.
- Whisper путает имена — давай --prompt с терминами и проверяй words.json перед прожигом субтитров.
