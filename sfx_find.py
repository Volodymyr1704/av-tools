"""Openverse: sfx_find.py "whoosh" [-n 10] [--get N]"""
import sys, json, os, urllib.request, urllib.parse, argparse
p = argparse.ArgumentParser(); p.add_argument("q"); p.add_argument("--get", type=int); p.add_argument("-n", type=int, default=10)
p.add_argument("--max-sec", type=float, default=15)
a = p.parse_args()
url = "https://api.openverse.org/v1/audio/?" + urllib.parse.urlencode({"q": a.q, "page_size": 40})
req = urllib.request.Request(url, headers={"User-Agent": "sfx-tool/1.0"})
res = json.load(urllib.request.urlopen(req, timeout=30))["results"]
res = [r for r in res if (r.get("duration") or 0) / 1000 <= a.max_sec][: a.n]
for i, r in enumerate(res, 1):
    print(f"{i:2}. {r['title'][:50]:50} {(r.get('duration') or 0)/1000:5.1f}s  {r.get('license')}  {r.get('source')}")
if a.get:
    r = res[a.get - 1]; os.makedirs("sfx", exist_ok=True)
    ext = os.path.splitext(urllib.parse.urlparse(r["url"]).path)[1] or ".mp3"
    out = f"sfx/{a.q.replace(' ','_')}_{a.get}{ext}"
    urllib.request.urlretrieve(r["url"], out)
    print("saved", out, "| автор:", r.get("creator"), "| лицензия:", r.get("license"), r.get("foreign_landing_url"))
