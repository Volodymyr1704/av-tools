src=open("/opt/av-tools/characters/stickman/example_time/scene.tpl.html").read()
i=src.index("const cl="); j=src.index("// заморозка"); lib=src[i:j]
HEAD='''<!DOCTYPE html><html><head><meta charset="utf-8"><style>body{margin:0;background:#000;overflow:hidden}svg{display:block;font-family:Montserrat,Inter,sans-serif}</style></head><body>
<svg id="s" width="1920" height="1080" viewBox="0 0 1920 1080"><defs><radialGradient id="vg" cx=".5" cy=".45" r=".75"><stop offset=".55" stop-color="#000" stop-opacity="0"/><stop offset="1" stop-color="#000"/></radialGradient></defs><g id="r"></g></svg><script>
const T=__T__,TOT=__TOT__,V=__V__,K=__K__,I='#17140f',RED='#e5383b',GRN='#1f9d55',YEL='#ffd23f',BLU='#38a3ff';
'''
open("scene.tpl.html","w").write(HEAD+lib+open("shots.js").read()+"\n</script></body></html>")
