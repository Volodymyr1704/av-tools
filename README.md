# av-tools — «уши» для Claude при работе с видео

Claude видит кадры, но не слышит звук. Эти скрипты это исправляют.

| Скрипт | Что делает |
|---|---|
| `sfx_find.py "whoosh" [--get N]` | Поиск и скачивание звуков в Openverse (5+ млн записей, без API-ключа) |
| `cues.py video.mp4` | Находит моменты, куда просится звук (смены сцен, таймкод + кадр) |
| `sfx_place.py in.mp4 out.mp4 a.mp3@1.25 b.wav@f37:0.6` | Ставит звук точно в кадр (секунда или кадр, громкость) |
| `listen.py video.mp4` | PANNs: что звучит по времени (527 классов звуков) |
| `transcribe.py video.mp4 --lang ru --srt out.srt` | Whisper: речь с таймкодами и субтитры |

## Установка
`bash setup.sh` — ставит зависимости, копирует скрипты в `/opt/av-tools/`.
Нужны: ffmpeg, Python 3, доступ к api.openverse.org, cdn.freesound.org, zenodo.org, openaipublic.azureedge.net.
