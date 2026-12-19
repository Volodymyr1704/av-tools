#!/usr/bin/env python3
"""Надеть костюм на Доктора Безумова.
python3 costume.py knight [-o doctor_knight.svg.part]   или   from costume import dress; svg = dress("knight")
Костюмы: costumes/*.json (recolor — замены в SVG, before_arms/after_arms — слои тела, head_top — поверх головы, defs — градиенты)."""
import json, os, sys, argparse
D = os.path.dirname(os.path.abspath(__file__))
def dress(name=None):
    s = open(os.path.join(D, "doctor.svg.part")).read()
    if not name or name == "lab": return s
    c = json.load(open(os.path.join(D, "costumes", name + ".json")))
    for a, b in c.get("recolor", {}).items(): s = s.replace(a, b)
    if c.get("before_arms"): s = s.replace(' <g id="arm">', c["before_arms"] + '\n <g id="arm">', 1)
    if c.get("after_arms"):
        i = s.index('<g id="arm">'); j = s.index('</g>', i) + 4; s = s[:j] + c["after_arms"] + s[j:]
    if c.get("head_top"):
        i = s.rindex('</g>\n</g>'); s = s[:i] + c["head_top"] + "\n " + s[i:]
    if c.get("defs"): s = f'<defs>{c["defs"]}</defs>\n' + s
    return s
if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("name", nargs="?"); ap.add_argument("-o"); a = ap.parse_args()
    if not a.name: print("костюмы:", ", ".join(f[:-5] for f in sorted(os.listdir(os.path.join(D, "costumes"))))); sys.exit()
    out = dress(a.name); (open(a.o, "w").write(out) if a.o else print(out))
