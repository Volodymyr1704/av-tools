#!/usr/bin/env python3
"""Бот «слушает» аудиокнигу ОНЛАЙН: проверка идёт на серверах GitHub, на компьютер ничего тяжёлого не ставится.
Нужны только Python 3.9+ и GitHub CLI (https://cli.github.com), один раз: gh auth login -s workflow
Запуск:   python online_check.py глава1.mp3 [--text глава1.txt] [--lang ru]
          python online_check.py папка      (все ещё не проверенные файлы; текст ищется рядом: глава1.txt)
Из бота:  from online_check import listen
          r = listen("глава1.mp3");  r["verdict"] -> "хорошо" | "послушать" | "брак";  r["message"] — готовый текст для пользователя;  r["problems"] — список мест
Работает через ПРИВАТНЫЙ репозиторий audiobook-check, после проверки удаляет оттуда аудио. Отчёт кладёт рядом: <файл>.report.json и .report.md"""
import argparse, json, os, shutil, subprocess, sys, tempfile, time, uuid
from pathlib import Path
REPO, WF = "audiobook-check", ".github/workflows/check.yml"
EXT = {".mp3", ".m4a", ".m4b", ".wav", ".ogg", ".opus", ".flac", ".aac", ".wma"}
say = lambda *a: print(*a, file=sys.stderr, flush=True)

def gh(*a, ok=False):
    r = subprocess.run(["gh", *map(str, a)], capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode and not ok: raise RuntimeError(f"gh {' '.join(map(str, a[:3]))}: {(r.stderr or r.stdout).strip()[:400]}")
    return r.stdout.strip() if r.returncode == 0 else None

def prepare():
    if not shutil.which("gh"): raise RuntimeError("Нет GitHub CLI. Установи: winget install GitHub.cli, открой новый терминал, затем: gh auth login -s workflow")
    me = gh("api", "user", "-q", ".login", ok=True)
    if not me: raise RuntimeError("Нет входа в GitHub. Выполни: gh auth login -s workflow")
    R = f"{me}/{REPO}"; priv = gh("api", f"repos/{R}", "-q", ".private", ok=True)
    if priv is None: raise RuntimeError(f"Нет репозитория {R} или нет доступа к нему")
    if priv != "true": raise RuntimeError(f"Репозиторий {R} публичный, книги увидят все. Сделай его приватным и запусти снова")
    if gh("api", f"repos/{R}/contents/{WF}", "--silent", ok=True) is None: raise RuntimeError(f"В {R} нет {WF}: положи туда check.yml, audiobook_check.py и requirements.txt из папки audiobook репозитория av-tools")
    if gh("release", "view", "inbox", "-R", R, ok=True) is None: gh("release", "create", "inbox", "-R", R, "--title", "inbox", "--notes", "Временные файлы для проверки")
    return R

def message(r):
    L = {"хорошо": "✅ {}: звучит хорошо", "послушать": "🟡 {}: есть места, которые стоит послушать", "брак": "❌ {}: есть брак"}[r["verdict"]].format(r["file"])
    P = sorted((p for p in r["problems"] if p["severity"] != "совет"), key=lambda p: (p["severity"] != "брак", p["t"]))
    return "\n".join([L] + [f"• {p['time']} — {p['what']}. Исправить: {p['fix']}" for p in P[:15]] + ([f"…и ещё {len(P) - 15}"] if len(P) > 15 else []))

def listen(path, text=None, lang="ru", timeout_min=360, repo=None):
    path = Path(path).resolve()
    if not path.is_file(): raise FileNotFoundError(path)
    if path.suffix.lower() not in EXT: raise ValueError(f"Не аудиофайл: {path.name}")
    if path.stat().st_size >= 2 * 1024 ** 3: raise ValueError("Файл больше 2 ГБ: раздели книгу на главы")
    if text is None and path.with_suffix(".txt").exists(): text = path.with_suffix(".txt")
    R = repo or prepare(); k = uuid.uuid4().hex[:12]; a, t = k + path.suffix.lower(), k + ".txt" if text else ""; run = None; up = []
    with tempfile.TemporaryDirectory() as d:
        try:
            for src, n in [(path, a)] + ([(Path(text), t)] if text else []):
                try: os.link(src, Path(d) / n)          # без копии, если диск тот же
                except OSError: shutil.copyfile(src, Path(d) / n)
                say("Отправляю", src.name); up.append(n); gh("release", "upload", "inbox", Path(d) / n, "-R", R); (Path(d) / n).unlink()
            for i in range(6):                           # новый workflow GitHub замечает не сразу
                if gh("workflow", "run", "check.yml", "-R", R, "-f", f"file={a}", "-f", f"text={t}", "-f", f"lang={lang}", ok=i < 5) is not None: break
                time.sleep(10)
            say("Слушаю онлайн, это займёт несколько минут…"); end = time.time() + timeout_min * 60
            while True:
                time.sleep(15)
                run = next((x for x in json.loads(gh("run", "list", "-R", R, "-w", "check.yml", "-L", 50, "--json", "databaseId,displayTitle,status,conclusion", ok=True) or "[]") if x["displayTitle"] == f"check {a}"), run)
                if run and run["status"] == "completed": break
                if time.time() > end: raise TimeoutError("Проверка не закончилась вовремя")
            if run["conclusion"] != "success": raise RuntimeError(f"Проверка на GitHub сломалась: https://github.com/{R}/actions/runs/{run['databaseId']}")
            gh("run", "download", run["databaseId"], "-R", R, "-n", "report", "-D", Path(d) / "out")
            r = json.loads(next((Path(d) / "out").rglob("*.report.json")).read_text(encoding="utf-8")); md = next((Path(d) / "out").rglob("*.report.md")).read_text(encoding="utf-8").replace(a, path.name)
        finally:
            for n in up:
                if gh("release", "delete-asset", "inbox", n, "-R", R, "-y", ok=True) is None: say("Не удалось удалить с GitHub:", n)
    r["file"] = path.name; r["message"] = message(r)
    path.with_name(path.name + ".report.json").write_text(json.dumps(r, ensure_ascii=False, indent=1), encoding="utf-8"); path.with_name(path.name + ".report.md").write_text(md, encoding="utf-8")
    return r

def main():
    for s in (sys.stdout, sys.stderr): hasattr(s, "reconfigure") and s.reconfigure(encoding="utf-8", errors="replace")
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); p.add_argument("path"); p.add_argument("--text"); p.add_argument("--lang", default="ru"); a = p.parse_args(); q = Path(a.path)
    F = sorted(f for f in q.rglob("*") if f.suffix.lower() in EXT and not f.with_name(f.name + ".report.json").exists()) if q.is_dir() else [q]
    if not F: return print("Новых файлов нет")
    bad = 0
    try: R = prepare()
    except RuntimeError as e: sys.exit(f"Ошибка: {e}")
    for f in F:
        try: print(listen(f, a.text if len(F) == 1 else None, a.lang, repo=R)["message"] + "\n")
        except Exception as e: bad = 1; print(f"⚠️ {f.name}: не проверено — {e}")
    sys.exit(bad)
if __name__ == "__main__": main()
