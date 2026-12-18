"""Поиск и скачивание звуков и музыки. Источники: Freesound (600k+, нужен ключ в окружении) и Openverse (без ключа, 10 новых поисков/день).
sfx_find.py "whoosh" [-n 10] [--get N] [--src auto|freesound|openverse] [--max-sec 15]
sfx_find.py "lofi chill" --music [--max-sec 240]
Лицензии: cc0 / by — можно в коммерции (by — указать автора); nc — НЕ для рекламы и монетизации."""
import sys, json, os, time, urllib.request, urllib.parse, urllib.error, argparse
p = argparse.ArgumentParser(); p.add_argument("q"); p.add_argument("--get", type=int); p.add_argument("-n", type=int, default=10)
p.add_argument("--max-sec", type=float, default=15); p.add_argument("--music", action="store_true"); p.add_argument("--src", default="auto", choices=["auto","freesound","openverse"])
p.add_argument("--commercial", action="store_true", help="только лицензии без NC"); p.add_argument("-o", default="sfx")
a = p.parse_args()
if a.music: a.max_sec = max(a.max_sec, 600)
mn = 30 if a.music else 0
UA = {"User-Agent": "av-tools/1.0"}
def fetch(url, tries=5):
    for k in range(tries):
        try: return urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=40)
        except urllib.error.HTTPError as e:
            if e.code != 429 or k == tries - 1: raise
            w = int(e.headers.get("Retry-After") or 0) or 10 * (k + 1)
            if w > 120: raise SystemExit(f"лимит исчерпан (ждать {w//60} мин)")
            print(f"лимит запросов, жду {w} с...", flush=True); time.sleep(w)
def freesound():
    q = {"query": a.q, "page_size": 30, "fields": "id,name,duration,license,username,previews,url,avg_rating,num_downloads",
         "filter": f"duration:[{mn} TO {a.max_sec}]", "sort": "score"}
    if a.music: q["filter"] += " tag:music"
    j = json.load(fetch("https://freesound.org/apiv2/search/text/?" + urllib.parse.urlencode(q)))
    lic = lambda u: "cc0" if "zero" in u else ("by-nc" if "nc" in u else ("by" if "by" in u else u))
    return [{"title": r["name"], "dur": r["duration"], "license": lic(r["license"]), "source": "freesound", "creator": r["username"],
             "url": r["previews"]["preview-hq-mp3"], "page": r["url"]} for r in j["results"]]
def openverse():
    j = json.load(fetch("https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode({"q": a.q, "page_size": 20})))
    return [{"title": r["title"], "dur": (r.get("duration") or 0)/1000, "license": r.get("license"), "source": r.get("source"),
             "creator": r.get("creator"), "url": r["url"], "page": r.get("foreign_landing_url")} for r in j["results"]]
res = None
for src in (["freesound","openverse"] if a.src == "auto" else [a.src]):
    try: res = (freesound if src == "freesound" else openverse)(); used = src; break
    except (urllib.error.HTTPError, urllib.error.URLError, SystemExit) as e:
        if a.src != "auto": raise
        print(f"[{src} недоступен: {getattr(e,'code',e)} — пробую дальше]", file=sys.stderr)
if res is None: raise SystemExit("ни один источник не ответил")
res = [r for r in res if mn <= r["dur"] <= a.max_sec and (not a.commercial or "nc" not in (r["license"] or ""))][: a.n]
print(f"Источник: {used}, найдено {len(res)}")
for i, r in enumerate(res, 1): print(f"{i:2}. {r['title'][:48]:48} {r['dur']:6.1f}s  {r['license']:6}  {r['source']}  @{r['creator']}")
if a.get:
    r = res[a.get - 1]; os.makedirs(a.o, exist_ok=True)
    ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1] or ".mp3"
    safe = "".join(c if c.isalnum() else "_" for c in a.q)[:30]
    out = f"{a.o}/{safe}_{a.get}{ext}"
    open(out, "wb").write(fetch(r["url"]).read())
    print("saved", out, "| автор:", r["creator"], "| лицензия:", r["license"], "|", r["page"])
    with open(os.path.join(a.o, "CREDITS.txt"), "a") as f: f.write(f"{os.path.basename(out)}: \"{r['title']}\" by {r['creator']} ({r['license']}) {r['page']}\n")
